#!/bin/sh
set -eu
[ "$(uname -s)" = Darwin ] || { echo "Build on macOS with Apple Command Line Tools." >&2; exit 1; }
root=$(CDPATH= cd "$(dirname "$0")/../.." && pwd)
xcrun --find swiftc >/dev/null || { echo "Install Apple Command Line Tools: xcode-select --install" >&2; exit 1; }
out="${1:-$root/dist-v0.6}"
mkdir -p "$out"
out=$(CDPATH= cd "$out" && pwd)
app="$out/SafeReport.app"
[ ! -e "$app" ] || { echo "SafeReport.app exists; move it or choose a new output directory." >&2; exit 1; }
stage=$(mktemp -d "$out/.safereport-build.XXXXXXXX")
trap 'rm -rf "$stage"' 0 HUP INT TERM
bundle="$stage/SafeReport.app"
mkdir -p "$bundle/Contents/MacOS" "$bundle/Contents/Resources/app/advanced" "$bundle/Contents/Resources/app/src"
cp "$root/distribution/macos/Info.plist" "$bundle/Contents/Info.plist"
arch=$(uname -m)
case "$arch" in arm64|x86_64) ;; *) echo "Unsupported macOS architecture: $arch" >&2; exit 1;; esac
xcrun swiftc -swift-version 5 -O -target "$arch-apple-macosx12.0" \
  -framework AppKit -framework WebKit -framework UniformTypeIdentifiers \
  "$root/distribution/macos/SafeReport.swift" -o "$bundle/Contents/MacOS/SafeReport"
# Explicit allowlist, never package reports, local weights, virtual environment or credentials.
for f in index.html LICENSE PRIVACY.md SECURITY.md THREAT_MODEL.md src/app.mjs src/style.css src/review.mjs src/workflow.mjs src/context-model.mjs src/local-ai.mjs src/reporting.mjs src/reporting-ui.mjs src/docx.mjs advanced/hybrid.mjs advanced/combined-risk.mjs advanced/server.py advanced/local_ner.py advanced/local_writer.py; do
  cp "$root/$f" "$bundle/Contents/Resources/app/$f"
done
cp "$root/distribution/macos/setup_runtime.py" "$root/distribution/macos/provision_writer.py" "$bundle/Contents/Resources/app/advanced/"
# Generate the original application icon from code, without third-party artwork.
xcrun swift "$root/distribution/macos/icon.swift" "$stage/icon.png"
mkdir "$stage/SafeReport.iconset"
for size in 16 32 128 256 512; do
  sips -z "$size" "$size" "$stage/icon.png" --out "$stage/SafeReport.iconset/icon_${size}x${size}.png" >/dev/null
  twice=$((size*2))
  sips -z "$twice" "$twice" "$stage/icon.png" --out "$stage/SafeReport.iconset/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil --convert icns "$stage/SafeReport.iconset" --output "$bundle/Contents/Resources/SafeReport.icns"
# Bind the compiled native source and icon inputs to the signed bundle.
(cd "$root" && shasum -a 256 distribution/macos/SafeReport.swift distribution/macos/icon.swift distribution/macos/Info.plist distribution/macos/build.sh) > "$bundle/Contents/Resources/native-source.sha256"
plutil -lint "$bundle/Contents/Info.plist"
if [ -n "${SAFEREPORT_SIGN_IDENTITY:-}" ]; then
  codesign --force --options runtime --timestamp --sign "$SAFEREPORT_SIGN_IDENTITY" "$bundle"
else
  codesign --force --sign - "$bundle"
fi
codesign --verify --strict --verbose=2 "$bundle"
mv "$bundle" "$app"
echo "Native candidate created: $app"
echo "Not notarized or sandboxed by this build. Runtime and weights are external. A public release requires separate signing and verification."
echo "Launch: open \"$app\""
