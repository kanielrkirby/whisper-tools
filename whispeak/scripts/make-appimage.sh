#!/bin/bash
set -e

BIN_PATH=$(nix-build --print-build-logs)
VERSION="0.1.0"
APPDIR="whispeak-$VERSION.AppDir"
OUTPUT="whispeak-$VERSION-x86_64.AppImage"

echo "Building AppImage for whispeak..."

rm -rf "$APPDIR" "$OUTPUT"
mkdir -p "$APPDIR"

mkdir -p "$APPDIR/usr/bin"
cp "$BIN_PATH/bin/whispeak" "$APPDIR/usr/bin/whispeak"
chmod +x "$APPDIR/usr/bin/whispeak"

mkdir -p "$APPDIR/usr/share/applications"
cat > "$APPDIR/usr/share/applications/com.github.whispeak.desktop" <<'EOF'
[Desktop Entry]
Name=whispeak
Comment=Text-to-speech from clipboard using OpenAI TTS
Exec=whispeak
Icon=com.github.whispeak
Type=Application
Terminal=true
Categories=Audio;Utility;
Keywords=audio;speech;tts;clipboard;
EOF

mkdir -p "$APPDIR/usr/share/metainfo"
cat > "$APPDIR/usr/share/metainfo/com.github.whispeak.metainfo.xml" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<component type="desktop-application">
  <id>com.github.whispeak</id>
  <name>whispeak</name>
  <summary>Dead-simple text-to-speech from clipboard using OpenAI TTS</summary>
  <description>
    <p>Read text from clipboard and speak it aloud using OpenAI's TTS API.</p>
  </description>
  <url type="homepage">https://github.com/kanielrkirby/whispeak</url>
  <url type="bugtracker">https://github.com/kanielrkirby/whispeak/issues</url>
  <metadata_license>MIT</metadata_license>
  <project_license>MIT</project_license>
  <developer_name>whispeak contributors</developer_name>
  <content_rating type="oars-1.1" />
  <releases>
    <release version="0.1.0" date="2025-02-11" />
  </releases>
</component>
EOF

cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/bash
SELF=$(readlink -f "$0")
HERE=$(dirname "$SELF")

export XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
export PATH="$HERE/usr/bin:$PATH"
exec "$HERE/usr/bin/whispeak" "$@"
EOF
chmod +x "$APPDIR/AppRun"

ARCHIVE_URL="https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage"
echo "Downloading appimagetool..."
curl -L -o appimagetool "$ARCHIVE_URL"
chmod +x appimagetool

echo "Creating AppImage..."
./appimagetool "$APPDIR" "$OUTPUT"

rm -rf "$APPDIR" appimagetool

echo "AppImage created: $OUTPUT"
