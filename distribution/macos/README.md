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
