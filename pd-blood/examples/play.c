/* Plays a patch on the default macOS output, computed live by the Blood engine.
   Usage: play DIR PATCH.pd [SECONDS] */
#include <AudioToolbox/AudioToolbox.h>
#include <math.h>
#include <mach/mach_time.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "pd.h"

#define RATE 44100

static uint64_t pd;
static float block[128];
static int used = 64;
static atomic_long frames, failed, late;
static _Atomic float peak;
static double worst_load, ns_per_tick;

static OSStatus render(void *ctx, AudioUnitRenderActionFlags *flags, const AudioTimeStamp *time,
    UInt32 bus, UInt32 count, AudioBufferList *io) {
    (void)ctx; (void)flags; (void)time; (void)bus;
    uint64_t start = mach_absolute_time();
    float *out = io->mBuffers[0].mData;
    float silence[128] = {0};
    for (UInt32 i = 0; i < count; i++) {
        if (used == 64) {
            if (!pdb_tick(pd, silence, 128, block, 128)) { memset(block, 0, sizeof block); failed++; }
            used = 0;
        }
        for (int c = 0; c < 2; c++) {
            float s = block[used * 2 + c];
            out[i * 2 + c] = s;
            if (fabsf(s) > peak) peak = fabsf(s);
        }
        used++;
    }
    double load = (mach_absolute_time() - start) * ns_per_tick / (count * 1e9 / RATE);
    if (load > worst_load) worst_load = load;
    if (load > 1) late++;
    frames += count;
    return noErr;
}

int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: play DIR PATCH.pd [SECONDS]\n"); return 2; }
    double seconds = argc > 3 ? atof(argv[3]) : 10;
    mach_timebase_info_data_t t;
    mach_timebase_info(&t);
    ns_per_tick = (double)t.numer / t.denom;
    pd = pdb_new(2, 2, RATE);
    if (!pdb_open(pd, (uint8_t *)argv[2], strlen(argv[2]), (uint8_t *)argv[1], strlen(argv[1]))) { puts("can't open the patch"); return 1; }
    pdb_dsp(pd, true);

    AudioComponentDescription want = { kAudioUnitType_Output, kAudioUnitSubType_DefaultOutput, kAudioUnitManufacturer_Apple, 0, 0 };
    AudioStreamBasicDescription format = { RATE, kAudioFormatLinearPCM, kAudioFormatFlagsNativeFloatPacked, 8, 1, 8, 2, 32, 0 };
    AURenderCallbackStruct callback = { render, NULL };
    AudioUnit unit;
    OSStatus e = AudioComponentInstanceNew(AudioComponentFindNext(NULL, &want), &unit);
    if (!e) e = AudioUnitSetProperty(unit, kAudioUnitProperty_StreamFormat, kAudioUnitScope_Input, 0, &format, sizeof format);
    if (!e) e = AudioUnitSetProperty(unit, kAudioUnitProperty_SetRenderCallback, kAudioUnitScope_Input, 0, &callback, sizeof callback);
    if (!e) e = AudioUnitInitialize(unit);
    if (!e) e = AudioOutputUnitStart(unit);
    if (e) { printf("audio device error %d\n", (int)e); return 1; }
    usleep((useconds_t)(seconds * 1e6));
    AudioOutputUnitStop(unit);
    AudioComponentInstanceDispose(unit);
    printf("played %.2f s, peak %.3f, failed blocks %ld, late callbacks %ld, worst load %.2f%%\n",
        (double)frames / RATE, (double)peak, (long)failed, (long)late, worst_load * 100);
    pdb_free(pd);
    return failed || late || !frames;
}
