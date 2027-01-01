# SafeReport for macOS — v0.3.0-alpha candidate

This native Swift/AppKit app opens an ephemeral WKWebView and starts its own Python inference service on a random IPv4 loopback port. It is a **local development candidate**, not a notarized, self-contained or independently audited application. No sensitive testimony.

## Build on your Mac

Requirements: macOS 12+ on either Apple Silicon or Intel, Apple Command Line Tools, and a compatible existing Python environment at `~/.safereport-ai/bin/python`. SafeReport uses the already provisioned model and manifest under `~/.safereport-models/`; neither runtime nor weights are included.

From the Git checkout (with Wi-Fi on for Git pull; the actual build does not download dependencies):

```sh
cd ~/safereport
git pull origin main
sh distribution/macos/build.sh
open dist/SafeReport.app
```

If `xcrun` reports missing Apple developer tools, run `xcode-select --install` and let Apple's installer finish, then repeat the build. When rebuilding, either move the previous app out of `dist/` or specify a new output directory: `sh distribution/macos/build.sh "$HOME/Desktop/SafeReport-candidate"`. The builder never overwrites an existing app. The first app can remain in dist or be dragged into Applications using Finder. The app has a local ad-hoc code signature, not a Developer ID signature. Do not bypass Gatekeeper for downloaded software.

The launcher looks for the existing environment, loads the model, and shows the interface. The advanced engine is not silently downgraded: Hybrid remains selected if weights are unavailable, and Standard requires explicit selection. Quit (Command-Q) or close the window to stop the associated service. A parent-pipe watchdog also closes the service if the launcher is terminated. No setup downloads or browser launch are performed.

## Verification on macOS

1. Build and run. Disconnect other network connections before a fictional demonstration. Confirm the model reads "Local transformer available". Select Hybrid and load an example. Review, decide, recheck, confirm, copy, and use native Save dialog. Quit and relaunch, verifying an empty report.
2. With the app closed, activate your existing environment and run `sh scripts/verify-integrated.sh`, then `python advanced/long_smoke.py`. Record the comparison JSON (including direct span coverage); never use real reports.
3. The existing browser security smoke check tests the separate web service. Native WebKit restrictions are not verified by the Chromium check; verify network behavior in the actual desktop environment separately.
4. The CI build attempts to compile and ad-hoc sign a native bundle on a hosted macOS runner. It is not a device/GUI verification or a signed public release.

## Security boundaries

The embedded view uses a nonpersistent website data store, a content blocker restricted to the specific loopback endpoint, navigation restrictions and no new windows. It uses a per-launch random capability passed via the child stdout handshake and required on inference API calls. The normal browser server still works separately without this private desktop session. A local process with sufficient access, malicious software, an altered runtime, or a compromised OS can bypass application restrictions. WebKit policy is not OS firewall isolation. Manual copying is possible; clipboard syncing, exported files, diagnostics and process/OS memory may persist. No secure erasure, encryption of exports, app sandbox, OS egress proof, Apple notarization or standalone distribution is claimed.

## v0.4: disk image, no-Terminal application onboarding

For the maintainer building on a Mac:
```sh
cd ~/safereport
git pull origin main
sh distribution/macos/package-dmg.sh
open dist-v0.4
```

This produces a versioned native bundle and compressed DMG with an Applications shortcut, original generated icon and instructions. The builder verifies the app signature and disk image and writes a SHA-256 sidecar. The default signature is ad-hoc; no public Developer ID notarization. An existing v0.3 app in `dist/` is not replaced. Use a fresh output folder to rebuild. For a trusted, reviewed public distribution a maintainer can supply an existing Apple Developer ID identity via `SAFEREPORT_SIGN_IDENTITY` and a notarytool keychain profile via `SAFEREPORT_NOTARY_PROFILE`; no credentials are supplied or stored here, and all platform checks still need to pass.

For an end user: open an approved disk image, drag the app into Applications, then launch. Choose English, French, or Swahili from onboarding. If Python 3.12 is absent, the wizard opens the official Python.org installer page only after the user selects that action. After installation, check again. The app creates a dedicated virtual environment locally with no dependency download. Standard mode is usable without the transformer. For advanced/hybrid, select **Setup & Diagnostics** at first launch, import a trusted wheelhouse folder and an authorized offline model folder, and then open SafeReport. The current runtime/model is reused where present; existing model folders are never overwritten automatically. Diagnostics test exact file hashes against the manifest and dependency presence, not publisher identity, compatibility or field readiness. A verified model can still fail loading; explicitly choose Standard or repair the setup.

### Preparing private offline packs (maintainer only)

In the existing reviewed, compatible Python 3.12 environment, while connected:
```sh
python distribution/macos/prepare-wheelhouse.py --output ../safereport-runtime-pack --reviewed-source
```
Downloads binary wheels of the installed dependency closure from PyPI. It refuses direct URL dependencies or dependency extras requiring manual closure review and writes exact local hash pins. Inspect and review all wheel licenses, provenance and dependency closure before transferring. A mismatch or unavailable wheel must be resolved by a maintainer, never bypass hash checks. This is not an independently approved lock.

For a private transfer of a provisioned checkpoint only if licensing and transfer authorization were reviewed:
```sh
python distribution/macos/prepare-model-pack.py --output ../safereport-model-pack --license-reviewed
```
The wizard accepts a folder containing `afroxlmr-large/` and its exact SHA-256 manifest. It refuses symlinks and executable/pickle-type files, verifies before and after copy, and does not modify a pre-existing model. Do not commit or distribute model weights or dependency packs without review. No automatic model download is performed; the separate connected provisioning CLI remains a maintainer tool.

The app's session menu includes end session and clear current SafeReport clipboard (only if the clipboard change count still matches the app's last copy). Files, synced copies and OS memory may persist. No secure erasure or OS-level isolation is promised.

### GitHub draft release
On GitHub Actions, the **macOS DMG candidate build** attempts the native compile, tests, DMG verification, source packaging and SHA-256 checks. It uploads artifacts. After review, run the workflow manually on main with **prepare_draft_release** checked; a successful build creates an unpublished draft prerelease with the DMG, source ZIP, checksums and release notes. Review clean-device evidence and signing before publishing. No model or runtime weights are included. If the repo restricts write workflows, the draft step may require repository-owner approval/settings.

## v0.5 candidate
Build with `sh distribution/macos/package-dmg.sh` and open `dist-v0.5`. Existing runtime and NER are reused. Native PDF/DOCX and explicit HTTPS transfer require native runtime verification. Optional writer packs remain separate; see the root README and reporting workflow. Central intake is a separate fictional demo.
