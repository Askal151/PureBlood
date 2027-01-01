/* Runs one patch in the original libpd and in the Blood engine, side by side.
   Compares every output sample bit for bit, and everything printed.
   Usage: compare DIR PATCH.pd [BLOCKS [LOG]]. With LOG, saves the printed text in LOG.c and LOG.blood.
   Exit status: 0 the same, 1 different, 2 can't run. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "z_libpd.h"
#include "pd.h"

#define CHANNELS 2
#define FRAMES 64
#define LOG_SIZE (1 << 20)

static char c_log[LOG_SIZE], b_log[LOG_SIZE];
static size_t c_used;

static void c_print(const char *s) {
    size_t n = strlen(s);
    if (c_used + n < LOG_SIZE) { memcpy(c_log + c_used, s, n); c_used += n; }
}

static void save(const char *base, const char *end, const char *text, size_t size) {
    char path[4096];
    snprintf(path, sizeof path, "%s%s", base, end);
    FILE *f = fopen(path, "wb");
    if (f) { fwrite(text, 1, size, f); fclose(f); }
}

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}

int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: compare DIR PATCH.pd [BLOCKS]\n"); return 2; }
    const char *dir = argv[1], *name = argv[2];
    long blocks = argc > 3 ? atol(argv[3]) : 2000;
    float in[CHANNELS * FRAMES], want[CHANNELS * FRAMES], got[CHANNELS * FRAMES];

    libpd_set_printhook(c_print);
    libpd_init();
    libpd_init_audio(CHANNELS, CHANNELS, 44100);
    c_used = 0;
    void *first_patch = libpd_openfile(name, dir);
    if (!first_patch) { printf("%-20s C Pd can't open it\n", name); return 2; }
    libpd_start_message(1); libpd_add_float(1); libpd_finish_message("pd", "dsp");

    uint64_t pd = pdb_new(CHANNELS, CHANNELS, 44100);
    if (!pdb_open(pd, (const uint8_t *)name, strlen(name), (const uint8_t *)dir, strlen(dir))) {
        printf("%-20s Blood can't open it: %s\n", name, blood_last_trap_msg());
        return 1;
    }
    pdb_dsp(pd, 1);

    long differ = 0, first = -1;
    double worst = 0, energy = 0, c_time = 0, b_time = 0;
    uint32_t seed = 1;
    // With REOPEN set, a second copy opens while the first plays, and then the first one closes.
    int reopen = getenv("REOPEN") != NULL;
    for (long b = 0; b < blocks; b++) {
        if (reopen && b == blocks / 3) {
            libpd_openfile(name, dir);
            pdb_open(pd, (const uint8_t *)name, strlen(name), (const uint8_t *)dir, strlen(dir));
        }
        if (reopen && b == blocks * 2 / 3) { libpd_closefile(first_patch); pdb_close(pd, 0); }
        for (int i = 0; i < CHANNELS * FRAMES; i++) {
            seed = seed * 1664525u + 1013904223u;
            in[i] = (int32_t)seed / 4294967296.0f;
        }
        double t0 = now();
        libpd_process_float(1, in, want);
        double t1 = now();
        int ok = pdb_tick(pd, in, CHANNELS * FRAMES, got, CHANNELS * FRAMES);
        b_time += now() - t1;
        c_time += t1 - t0;
        if (!ok) { printf("%-20s Blood stopped at block %ld: %s\n", name, b, blood_last_trap_msg()); return 1; }
        for (int i = 0; i < CHANNELS * FRAMES; i++) {
            energy += want[i] * want[i];
            if (memcmp(&want[i], &got[i], 4)) {
                if (first < 0) first = b;
                differ++;
                double d = fabs((double)want[i] - got[i]);
                if (!(d <= worst)) worst = d;
            }
        }
    }
    size_t used = 0, n;
    while (used < LOG_SIZE - 1 && (n = pdb_read_log(pd, (uint8_t *)b_log + used, LOG_SIZE - 1 - used))) used += n;
    b_log[used] = c_log[c_used] = 0;
    if (argc > 4) { save(argv[4], ".c", c_log, c_used); save(argv[4], ".blood", b_log, used); }
    int same_text = used == c_used && !memcmp(b_log, c_log, used);
    printf("%-20s samples %ld, differ %ld, worst %g, rms %.4f, text %s (%zu bytes), ns/block C %.0f Blood %.0f\n",
        name, blocks * CHANNELS * FRAMES, differ, worst, sqrt(energy / (blocks * CHANNELS * FRAMES)),
        same_text ? "same" : "DIFFERENT", c_used, c_time / blocks * 1e9, b_time / blocks * 1e9);
    if (first >= 0) printf("    first different sample in block %ld\n", first);
    if (!same_text) {
        const char *c = c_log, *p = b_log;
        for (int shown = 0; shown < 12 && (*c || *p);) {
            int cl = (int)strcspn(c, "\n"), pl = (int)strcspn(p, "\n");
            if (cl != pl || memcmp(c, p, cl)) { printf("    C     | %.*s\n    Blood | %.*s\n", cl, c, pl, p); shown++; }
            c += cl + (c[cl] == '\n'); p += pl + (p[pl] == '\n');
        }
    }
    pdb_free(pd);
    return differ || !same_text;
}
