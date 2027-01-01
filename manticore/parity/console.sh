# Runs public test programs on the console of app/nes.blood.
#   sh parity/console.sh CHECKOUT    of https://github.com/christopherpow/nes-test-roms
# It prints each one that fails, and how many pass. Needs blood and BLOOD_CC, as build.sh does.
set -e
here=$(cd "$(dirname "$0")" && pwd)
roms=$(cd "$1" && pwd)
out=$(mktemp -d)
mkdir "$out/app"
cp "$here/../app/nes_sound.blood" "$out/app/"
cat > "$out/package.blood" <<'END'
/// The console alone, for test programs.
Package { name: "console", ffi: Ffi { symbols: ["tb_*"] } }
END
cat "$here/../app/nes.blood" - > "$out/app/nes.blood" <<'END'

priv fn with_nes<R>(handle: u64, move other: R, run: (mut Nes) -> R) -> R {
    let taken = std.hot.try_box_take<Nes>(handle)
    let .Some(n) = move taken else { return other }
    let answer = run(mut n)
    let _ = std.hot.try_box_put<Nes>(handle, move n)
    answer
}

@export("tb_new")
pub fn tb_new(file: [u8]) -> u64 {
    if !refuses(file).is_empty() { return 0 }
    let n = Nes.new()
    n.insert(file)
    std.hot.try_box_new_shared<Nes>(move n).ok() ?? 0
}

/// The registers from 0, the processor's memory from 0x10000, and the map of the screen from 0x20000.
@export("tb_get")
pub fn tb_get(handle: u64, what: u64) -> u64 {
    with_nes(handle, 0, { mut n =>
        if what >= 0x20000 { return n.names[(what - 0x20000) & 2047].to_u64() }
        if what >= 0x12000 { return n.extra[what & 8191].to_u64() }
        if what >= 0x10000 { return n.ram[what & 2047].to_u64() }
        let all: [u64; 6] = [n.pc, n.a, n.x, n.y, n.p, n.s]
        if what < 6 { all[what] } else { 0 }
    })
}

@export("tb_pc")
pub fn tb_pc(handle: u64, pc: u64) { with_nes(handle, (), { mut n => n.pc = pc }) }

@export("tb_reset")
pub fn tb_reset(handle: u64) { with_nes(handle, (), { mut n => n.reset() }) }

/// Runs for at least so many cycles. With 0 that is one instruction.
@export("tb_run")
pub fn tb_run(handle: u64, cycles: u64) {
    with_nes(handle, (), { mut n =>
        let done: u64 = 0
        loop {
            let took = n.step()
            let _ = n.audio.run(took)
            done += took
            if done >= cycles { return () }
        }
    })
}
END
cd "$out"
blood build . --release --emit staticlib --emit-header tb.h -o libtb.a
/usr/bin/clang -O2 -Wall -I. -mmacosx-version-min=15.0 "$here/console.c" libtb.a -o console
./console log "$roms/other/nestest.nes" "$roms/other/nestest.log"
cd "$roms"
for d in instr_test-v3/rom_singles blargg_nes_cpu_test5 cpu_timing_test6 instr_timing/rom_singles branch_timing_tests instr_misc/rom_singles cpu_interrupts_v2/rom_singles cpu_reset \
    ppu_vbl_nmi/rom_singles vbl_nmi_timing blargg_ppu_tests_2005.09.15b sprite_hit_tests_2005.10.05 sprite_overflow_tests oam_read ppu_read_buffer \
    apu_test/rom_singles apu_reset blargg_apu_2005.07.30 mmc3_test; do ls $d/*.nes; done > "$out/list"
xargs -P 6 -n 1 "$out/console" test < "$out/list" | sort > "$out/results"
grep -v "^PASS" "$out/results" || true
echo "$(grep -c "^PASS" "$out/results") of $(grep -c "" "$out/list") test programs pass"
