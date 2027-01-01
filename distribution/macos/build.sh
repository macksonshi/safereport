#!/bin/sh
set -eu
[ "$(uname -s)" = Darwin ] || { echo "Build on macOS with Apple Command Line Tools." >&2; exit 1; }
root=$(CDPATH= cd "$(dirname "$0")/../.." && pwd)
xcrun --find swiftc >/dev/null || { echo "Install Apple Command Line Tools: xcode-select --install" >&2; exit 1; }
out="${1:-$root/dist}"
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
for f in index.html LICENSE PRIVACY.md SECURITY.md THREAT_MODEL.md src/app.mjs src/style.css src/review.mjs src/workflow.mjs src/context-model.mjs src/local-ai.mjs advanced/hybrid.mjs advanced/combined-risk.mjs advanced/server.py advanced/local_ner.py; do
  cp "$root/$f" "$bundle/Contents/Resources/app/$f"
done
plutil -lint "$bundle/Contents/Info.plist"
codesign --force --sign - "$bundle"
codesign --verify --strict --verbose=2 "$bundle"
mv "$bundle" "$app"
echo "Native candidate created: $app"
echo "Ad-hoc local signature only; not notarized, signed by Developer ID, sandboxed, or standalone."
echo "Launch: open \"$app\""
