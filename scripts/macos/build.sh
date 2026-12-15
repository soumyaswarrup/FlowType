#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ ${1:-all} != sign ]]; then
mkdir -p build
python -c "from branding import mark; mark(1024).save('build/FlowType.icns')"
python -m PyInstaller --clean --noconfirm --windowed --name FlowType \
  --osx-bundle-identifier com.soumyaswarrup.flowtype --icon build/FlowType.icns \
  --add-data "PRIVACY.md:." --collect-data faster_whisper --collect-binaries ctranslate2 \
  --hidden-import pystray._darwin --hidden-import pynput.keyboard._darwin \
  --hidden-import pynput.mouse._darwin --hidden-import pyttsx3.drivers.nsss flowtype.py
fi
if [[ ${1:-all} == package ]]; then exit 0; fi
app=dist/FlowType.app
/usr/libexec/PlistBuddy -c "Add :NSMicrophoneUsageDescription string FlowType uses your microphone for local speech recognition when you start dictation." "$app/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString 1.6.0" "$app/Contents/Info.plist"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
ditto -c -k --keepParent "$app" "FlowType-macOS-$(uname -m).zip"
