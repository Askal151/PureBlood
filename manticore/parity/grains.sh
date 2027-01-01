# Builds and runs grains.cc with the original source, without fused multiply-adds, as Blood computes.
# Two lines of a copy of it are mended first:
#  - window.h: a cleanup in 2023 lost `done_ = false`, and since then the stretch mode is silent.
#  - correlator.cc: it shifts 32 bits by 32. That gives 0 on the module, but not on every computer.
set -e
here=$(cd "$(dirname "$0")" && pwd)
out=$(mktemp -d)
cp -R "$1/clouds" "$1/stmlib" "$out/"
cd "$out"
sed -i '' 's/^    phase_ = 0;$/    phase_ = 0; done_ = false;/' clouds/dsp/window.h
sed -i '' 's/destination\[i + 1\] >> (32 - offset_bits)/(offset_bits ? destination[i + 1] >> (32 - offset_bits) : 0)/' clouds/dsp/correlator.cc
grep -q 'done_ = false' clouds/dsp/window.h
grep -q 'offset_bits ?' clouds/dsp/correlator.cc
clang++ -O2 -ffp-contract=off -std=c++11 -DTEST -w -I. -o grains "$here/grains.cc" \
    clouds/dsp/*.cc clouds/dsp/pvoc/*.cc clouds/resources.cc stmlib/dsp/*.cc stmlib/utils/random.cc
./grains
