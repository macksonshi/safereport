#!/bin/sh
set -eu
[ "$(uname -s)" = Darwin ] || { echo "DMG packaging requires macOS." >&2; exit 1; }
root=$(CDPATH= cd "$(dirname "$0")/../.." && pwd)
out="${1:-$root/dist-v0.6}"
mkdir -p "$out"; out=$(CDPATH= cd "$out" && pwd)
arch=$(uname -m)
dmg="$out/SafeReport-0.6.0-alpha-$arch.dmg"
[ ! -e "$dmg" ] || { echo "DMG exists; choose a new output directory." >&2; exit 1; }
# Build the exact source revision; output must be a new app or a verified existing one.
app="$out/SafeReport.app"
if [ -e "$app" ]; then
  [ -z "${SAFEREPORT_SIGN_IDENTITY:-}" ] || { echo "Use a fresh output directory for Developer ID signing." >&2; exit 1; }
else
  sh "$root/distribution/macos/build.sh" "$out"
fi
codesign --verify --strict --verbose=2 "$app"
(cd "$root" && shasum -a 256 -c "$app/Contents/Resources/native-source.sha256")
version=$( /usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' "$app/Contents/Info.plist")
[ "$version" = 0.6.0 ] || { echo "Wrong bundle version; rebuild in a fresh directory." >&2; exit 1; }
# Check signed embedded files against current checked-out files; do not package stale app source.
for f in index.html src/app.mjs src/style.css src/workflow.mjs src/review.mjs src/context-model.mjs src/local-ai.mjs src/reporting.mjs src/reporting-ui.mjs src/docx.mjs advanced/server.py advanced/local_ner.py advanced/local_writer.py advanced/hybrid.mjs advanced/combined-risk.mjs; do
  cmp "$root/$f" "$app/Contents/Resources/app/$f"
done
cmp "$root/distribution/macos/setup_runtime.py" "$app/Contents/Resources/app/advanced/setup_runtime.py"
stage=$(mktemp -d "$out/.dmg-stage.XXXXXXXX")
trap 'rm -rf "$stage"' 0 HUP INT TERM
ditto "$app" "$stage/SafeReport.app"
ln -s /Applications "$stage/Applications"
cp "$root/distribution/macos/START-HERE.txt" "$stage/START-HERE.txt"
hdiutil create -volname "SafeReport 0.5 Alpha" -srcfolder "$stage" -format UDZO -fs HFS+ "$dmg"
hdiutil verify "$dmg"
# Developer ID signing / notarization are optional, never implied by an ad-hoc signature.
if [ -n "${SAFEREPORT_SIGN_IDENTITY:-}" ]; then
  codesign --force --timestamp --sign "$SAFEREPORT_SIGN_IDENTITY" "$dmg"
  if [ -n "${SAFEREPORT_NOTARY_PROFILE:-}" ]; then
    xcrun notarytool submit "$dmg" --keychain-profile "$SAFEREPORT_NOTARY_PROFILE" --wait
    xcrun stapler staple "$dmg"
    xcrun stapler validate "$dmg"
  fi
fi
(cd "$out" && shasum -a 256 "$(basename "$dmg")" > "$(basename "$dmg").sha256")
cat "$dmg.sha256"
echo "Created $dmg. Runtime and model weights are separate; verify on a clean Mac."
