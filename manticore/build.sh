#!/bin/sh
# Builds build/Manticore.app for this Mac. Needs blood, and clang for it in BLOOD_CC.
set -eu
cd "$(dirname "$0")"
app=build/Manticore.app/Contents
mkdir -p "$app/MacOS"
blood build manticore --release --emit staticlib --emit-header build/manticore.h -o build/libmanticore.a
/usr/bin/clang -O2 -fobjc-arc -Wall -mmacosx-version-min=15.0 -Ibuild mac/host.m build/libmanticore.a \
    -framework Cocoa -framework QuartzCore -framework IOSurface -framework AudioToolbox -framework AVFoundation -framework UniformTypeIdentifiers -o "$app/MacOS/Manticore"
mkdir -p "$app/Resources"
cp LICENSE-CLOUDS.txt ../pd-blood/LICENSE-PD.txt "$app/Resources/"
cp mac/Info.plist "$app/Info.plist"
codesign --force --sign - build/Manticore.app
echo build/Manticore.app
