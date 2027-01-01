#!/bin/sh
# Builds the engine and compares every patch with the original libpd. REOPEN=1 also opens a second
# copy of each patch and closes the first one while they play. LIBPD is the libpd checkout,
# and LIBPD_A its static library, built without fused or reordered floating-point math.
set -u
cd "$(dirname "$0")/.."
: "${LIBPD:=../libpd}" "${LIBPD_A:=../build/libpd-strict/libpd.a}" "${BLOOD_CC:=cc}"
mkdir -p build
blood build pd_c --release --emit staticlib --emit-header build/pd.h -o build/libpdblood.a || exit 2
cc -O2 -Ibuild -I"$LIBPD/libpd_wrapper" -I"$LIBPD/pure-data/src" parity/compare.c \
    build/libpdblood.a "$LIBPD_A" -lpthread -ldl -lm -o build/compare 2>build/link.log || { cat build/link.log; exit 2; }
ls parity/patches | grep '^[a-z].*\.pd$' | xargs -P 4 -I{} sh -c './build/compare parity/patches {} "${1:-2000}" || echo "    FAILED {}"' _ "${1:-2000}"
