#!/usr/bin/env bash
# Usage: embed-watch.sh <Madeira.app> <iphone-bundle-id>   (macOS + Xcode; run before signing/zipping the IPA)
# Skip this script = no watch app. Needs watchOS SDK.
set -euo pipefail
APP="$1"; BID="$2"; HERE="$(cd "$(dirname "$0")" && pwd)"
W="$APP/Watch/MadeiraWatch.app"; rm -rf "$APP/Watch"; mkdir -p "$W"
SDK=$(xcrun --sdk watchos --show-sdk-path)
for T in arm64_32-apple-watchos10.0 arm64-apple-watchos10.0; do
  xcrun swiftc -parse-as-library -O -sdk "$SDK" -target "$T" -o "$W/MadeiraWatch.$T" "$HERE"/Sources/*.swift
done
lipo -create "$W"/MadeiraWatch.* -output "$W/MadeiraWatch"; rm -f "$W"/MadeiraWatch.*-*
cat > "$W/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>MadeiraWatch</string>
<key>CFBundleIdentifier</key><string>$BID.watchkitapp</string>
<key>CFBundleName</key><string>Madeira</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string><key>CFBundleVersion</key><string>1</string>
<key>CFBundleSupportedPlatforms</key><array><string>WatchOS</string></array>
<key>MinimumOSVersion</key><string>10.0</string>
<key>UIDeviceFamily</key><array><integer>4</integer></array>
<key>WKApplication</key><true/>
<key>WKCompanionAppBundleIdentifier</key><string>$BID</string>
<key>WKRunsIndependentlyOfCompanionApp</key><false/>
</dict></plist>
P
echo "embedded $W (unsigned; signer must sign it with its own profile)"
