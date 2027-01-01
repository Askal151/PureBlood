// Prints checksums, for each mode and both qualities, of what the original granular processor makes of a made-up sound and a made-up series of knob settings.
// `app/grains_tests.blood` feeds the same to the port and compares. Run it with `sh parity/grains.sh <folder of pichenettes/eurorack>`.
#include <cstdio>
#include <cstring>
#include "clouds/dsp/granular_processor.h"
#include "stmlib/utils/random.h"

static uint8_t large_memory[118784], small_memory[65536 - 128];
static clouds::GranularProcessor processor;
static uint32_t state = 1;

static uint32_t draw() { return (state = state * 1103515245u + 12345u) >> 8; }
static float part(uint32_t x) { return (x & 255) / 256.0f; }

static void run(int mode, bool rough) {
    state = 1;
    stmlib::Random::Seed(0x21);
    memset(large_memory, 0, sizeof large_memory);
    memset(small_memory, 0, sizeof small_memory);
    memset(&processor, 0, sizeof processor);
    processor.Init(large_memory, sizeof large_memory, small_memory, sizeof small_memory);
    processor.set_num_channels(2);
    processor.set_low_fidelity(rough);
    processor.set_playback_mode((clouds::PlaybackMode)mode);
    processor.Prepare();
    clouds::Parameters *p = processor.mutable_parameters();
    uint32_t sum = 2166136261u;
    int saw = 0, loudest = 0;
    for (int block = 0; block < 4000; block++) {
        if (block % 80 == 0) {
            uint32_t a = draw(), b = draw(), c = draw(), d = draw();
            p->position = part(a);
            p->size = part(a >> 8);
            p->pitch = (int)((a >> 16) & 63) * 0.75f - 24.0f;
            p->density = part(b);
            p->texture = part(b >> 8);
            p->stereo_spread = part(b >> 16);
            p->feedback = part(c);
            p->reverb = part(c >> 8);
            p->dry_wet = part(c >> 16);
            p->freeze = (d & 3) == 0;
        }
        p->trigger = block % 37 == 0;
        p->gate = block / 100 % 3 == 1;
        clouds::ShortFrame in[32], out[32];
        for (int i = 0; i < 32; i++) {
            saw = (saw + 311 + (block / 200) * 97) & 32767;
            in[i].l = (short)(saw - 16384 + (int)(draw() & 4095) - 2048);
            in[i].r = (short)(((saw * 3) & 32767) - 16384 + (int)(draw() & 4095) - 2048);
        }
        processor.Prepare();
        processor.Process(in, out, 32);
        for (int i = 0; i < 32; i++) {
            sum = (sum ^ (uint16_t)out[i].l) * 16777619u;
            sum = (sum ^ (uint16_t)out[i].r) * 16777619u;
            if (out[i].l > loudest) loudest = out[i].l;
        }
        if (block % 500 == 499) printf("%u%s", sum, block == 3999 ? "\n" : ", ");
    }
    fprintf(stderr, "mode %d, rough %d: loudest %d\n", mode, rough, loudest);
}

int main() {
    for (int mode = 0; mode < 4; mode++) for (int rough = 0; rough < 2; rough++) run(mode, rough);
}
