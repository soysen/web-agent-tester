#!/bin/bash
# Build the native macOS "WebAgentTester.app" (Cocoa/WebKit shell around scripts/studio.py).
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
APP_NAME="WebAgentTester"
APP_DIR="$PROJECT_DIR/dist/$APP_NAME.app"

rm -rf "$APP_DIR"
mkdir -p "$APP_DIR/Contents/MacOS" "$APP_DIR/Contents/Resources"

clang -fobjc-arc -framework Cocoa -framework WebKit \
      -o "$APP_DIR/Contents/MacOS/$APP_NAME" "$SCRIPT_DIR/app/main.m"

if [ -f "$PROJECT_DIR/assets/icon.icns" ]; then
  cp "$PROJECT_DIR/assets/icon.icns" "$APP_DIR/Contents/Resources/icon.icns"
fi

cat > "$APP_DIR/Contents/Info.plist" << PLIST_EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key><string>$APP_NAME</string>
    <key>CFBundleIconFile</key><string>icon.icns</string>
    <key>CFBundleIdentifier</key><string>com.webagenttester.app</string>
    <key>CFBundleName</key><string>WebAgentTester</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>1.0</string>
    <key>LSMinimumSystemVersion</key><string>11.0</string>
    <key>NSHighResolutionCapable</key><true/>
    <key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
    <key>StudioProjectDir</key><string>$PROJECT_DIR</string>
</dict>
</plist>
PLIST_EOF

codesign --force --deep --sign - "$APP_DIR"
echo "Built: $APP_DIR"

for dest in "/Applications" "$HOME/Desktop"; do
  if [ -d "$dest/$APP_NAME.app" ]; then
    rm -rf "$dest/$APP_NAME.app" && cp -R "$APP_DIR" "$dest/"
    echo "Updated: $dest/$APP_NAME.app"
  fi
done
