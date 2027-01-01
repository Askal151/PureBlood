#!/bin/sh
# Builds build/PureBlood.app for this Mac. Needs blood, and clang for it in BLOOD_CC.
set -eu
cd "$(dirname "$0")"
app=build/PureBlood.app/Contents
mkdir -p "$app/MacOS"
blood build manticore --release --emit staticlib --emit-header build/manticore.h -o build/libmanticore.a
/usr/bin/clang -O2 -fobjc-arc -Wall -mmacosx-version-min=15.0 -Ibuild mac/host.m build/libmanticore.a \
    -framework Cocoa -framework QuartzCore -framework IOSurface -framework AudioToolbox -framework AVFoundation -framework UniformTypeIdentifiers -o "$app/MacOS/PureBlood"
mkdir -p "$app/Resources"
cp LICENSE-CLOUDS.txt ../pd-blood/LICENSE-PD.txt "$app/Resources/"
# The recordings that the first desk plays, with the words of the library about who made them.
rm -rf "$app/Resources/Library"
sed -n 's/^ *sound [0-9 ]*lib //p' app/starter.blood | while read -r name; do
    mkdir -p "$app/Resources/Library/$(dirname "$name")"
    cp "../library/$name" "$app/Resources/Library/$name"
done
sed '/^group /,$d' ../library/SonicLab/library.txt > "$app/Resources/Library/SonicLab/CREDITS.txt"
cp mac/Info.plist "$app/Info.plist"
codesign --force --sign - build/PureBlood.app
echo build/PureBlood.app
