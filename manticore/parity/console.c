// Runs test programs for the NES on the console of app/nes.blood. console.sh builds it.
//   console log nestest.nes nestest.log    compares the registers before each instruction with a log of a good emulator
//   console test FILE.nes                  runs a test program for up to 30 seconds and prints what it says
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tb.h"

static uint64_t memory(uint64_t nes, int at) { return tb_get(nes, 0x10000 + at); }

int main(int argc, char **argv) {
    if (argc < 3) return 2;
    FILE *f = fopen(argv[2], "rb");
    if (!f) return 2;
    fseek(f, 0, SEEK_END);
    size_t size = ftell(f);
    rewind(f);
    uint8_t *file = malloc(size + 1);
    size = fread(file, 1, size, f);
    fclose(f);
    uint64_t nes = tb_new(file, size);
    if (!nes) { printf("REFUSED  %s\n", argv[2]); return 0; }

    if (!strcmp(argv[1], "log") && argc > 3) {
        char line[300];
        int count = 0;
        f = fopen(argv[3], "r");
        if (!f) return 2;
        tb_pc(nes, 0xc000);
        while (fgets(line, sizeof line, f)) {
            unsigned want[6];
            char *rest = strstr(line, "A:");
            if (!rest || sscanf(line, "%x", &want[0]) != 1 || sscanf(rest, "A:%x X:%x Y:%x P:%x SP:%x", &want[1], &want[2], &want[3], &want[4], &want[5]) != 5) return 2;
            for (int i = 0; i < 6; i++) if (tb_get(nes, i) != want[i]) { printf("FAIL     line %d: %s", count + 1, line); return 1; }
            tb_run(nes, 0);
            count++;
        }
        printf("PASS     %d lines of %s\n", count, argv[3]);
        return 0;
    }

    // Newer programs write their state to 0x6000 and words after it. 0x81 asks for RESET a moment later.
    int state = -1, wait = 0;
    for (int frame = 0; frame < 60 * 30; frame++) {
        tb_run(nes, 29780);
        if (memory(nes, 0x6001) != 0xde || memory(nes, 0x6002) != 0xb0 || memory(nes, 0x6003) != 0x61) continue;
        int now = (int)memory(nes, 0x6000);
        if (now == 0x81) { if (++wait == 10) tb_reset(nes); if (wait > 60) wait = 0; }
        else if (now < 0x80) { state = now; break; }
    }
    char text[1000] = "";
    int n = 0;
    if (state >= 0) { for (int c; n < 300 && (c = (int)memory(nes, 0x6004 + n)); n++) text[n] = c == '\n' ? ' ' : (char)c; }
    // Older ones only write on the screen.
    else for (int i = 0; i < 960; i++) {
        int c = tb_get(nes, 0x20000 + i) & 127;
        if (c < 33 || c > 126) c = ' ';
        if (c != ' ' || (n && text[n - 1] != ' ')) text[n++] = (char)c;
    }
    int good = state >= 0 ? state == 0 : strstr(text, "PASSED") || strstr(text, "All tests complete") || !strncmp(text, "$01", 3);
    printf("%s     %s%s%.150s\n", good ? "PASS" : "FAIL", argv[2], good ? "" : ": ", good ? "" : text);
    return 0;
}
