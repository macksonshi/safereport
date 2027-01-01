import AppKit
import WebKit
import UniformTypeIdentifiers
import Foundation

// Native candidate: an ephemeral WKWebView over a per-launch loopback service.
// The external Python environment & checkpoint are deliberately not embedded.
final class Desktop: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler {
    private var window: NSWindow!
    private var web: WKWebView?
    private var service: Process?
    private var keepAlive: Pipe?
    private var output: Pipe?
    private var startup = Data()
    private var port: Int?
    private var rulesID: String?
    private var stopping = false
    private var startupTimer: Timer?
    private let status = NSTextField(labelWithString: "Checking the local runtime and model…")

    func applicationDidFinishLaunching(_ notification: Notification) {
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "Quit SafeReport", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        let edit = NSMenu(title: "Edit")
        edit.addItem(withTitle: "Cut", action: Selector(("cut:")), keyEquivalent: "x")
        edit.addItem(withTitle: "Copy", action: Selector(("copy:")), keyEquivalent: "c")
        edit.addItem(withTitle: "Paste", action: Selector(("paste:")), keyEquivalent: "v")
        edit.addItem(withTitle: "Select All", action: Selector(("selectAll:")), keyEquivalent: "a")
        let menu = NSMenu()
        for sub in [appMenu, edit] { let item = NSMenuItem(); item.submenu = sub; menu.addItem(item) }
        NSApp.mainMenu = menu
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1120, height: 820),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "SafeReport · Experimental alpha"
        window.minSize = NSSize(width: 660, height: 500)
        window.isReleasedWhenClosed = false
        status.alignment = .center
        status.font = .systemFont(ofSize: 17, weight: .medium)
        status.lineBreakMode = .byWordWrapping
        status.maximumNumberOfLines = 4
        let holder = NSView()
        holder.addSubview(status)
        status.translatesAutoresizingMaskIntoConstraints = false
        NSLayoutConstraint.activate([
            status.centerXAnchor.constraint(equalTo: holder.centerXAnchor),
            status.centerYAnchor.constraint(equalTo: holder.centerYAnchor),
            status.leadingAnchor.constraint(greaterThanOrEqualTo: holder.leadingAnchor, constant: 32),
            status.trailingAnchor.constraint(lessThanOrEqualTo: holder.trailingAnchor, constant: -32)
        ])
        window.contentView = holder
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        launch()
    }

    private func launch() {
        let python = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent(".safereport-ai/bin/python")
        guard FileManager.default.isExecutableFile(atPath: python.path),
              let root = Bundle.main.resourceURL?.appendingPathComponent("app") else {
            fail("Local runtime not found", "SafeReport requires the existing ~/.safereport-ai Python environment. Follow the macOS README to prepare it. No downloads are started automatically.")
            return
        }
        let script = root.appendingPathComponent("advanced/server.py")
        guard FileManager.default.fileExists(atPath: script.path) else {
            fail("Application resources are missing", "Rebuild SafeReport from the reviewed repository.")
            return
        }
        let p = Process()
        let pipe = Pipe()
        let life = Pipe()
        p.executableURL = python
        p.currentDirectoryURL = root
        p.arguments = ["-u", script.path, "--desktop", "--port", "0"]
        // Avoid running arbitrary Python startup hooks from a caller's environment.
        var environment = ProcessInfo.processInfo.environment
        for key in ["PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                    "http_proxy", "https_proxy", "all_proxy", "HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"] {
            environment.removeValue(forKey: key)
        }
        environment["PYTHONNOUSERSITE"] = "1"
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["HF_HUB_OFFLINE"] = "1"
        environment["TRANSFORMERS_OFFLINE"] = "1"
        p.environment = environment
        p.standardInput = life
        p.standardOutput = pipe
        p.standardError = FileHandle.nullDevice
        service = p
        output = pipe
        keepAlive = life
        pipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty else { return }
            DispatchQueue.main.async { self?.handleStartup(data) }
        }
        p.terminationHandler = { [weak self] _ in
            DispatchQueue.main.async {
                guard let self = self, !self.stopping else { return }
                self.fail("Local service stopped", "Close and relaunch SafeReport. Unsaved in-memory work is not recoverable.")
            }
        }
        do {
            try p.run()
            // Parent does not need this end. Closing the write end on termination signals EOF to the child.
            try? life.fileHandleForReading.close()
            startupTimer = Timer.scheduledTimer(withTimeInterval: 120, repeats: false) { [weak self] _ in
                self?.fail("Local service did not start", "Check your Python environment and locally provisioned model before retrying.")
            }
        } catch {
            fail("Cannot start SafeReport", "Check that the required Python environment is installed and executable.")
        }
    }

    private func handleStartup(_ data: Data) {
        guard !stopping, port == nil else { return }
        startup.append(data)
        guard startup.count <= 65536 else {
            fail("Invalid service startup response", "The service did not complete the expected local handshake."); return
        }
        while let newline = startup.firstIndex(of: 10) {
            let line = String(decoding: startup[..<newline], as: UTF8.self)
            startup.removeSubrange(...newline)
            guard line.hasPrefix("SAFEREPORT_READY ") else { continue }
            let payload = Data(line.dropFirst("SAFEREPORT_READY ".count).utf8)
            guard let object = try? JSONSerialization.jsonObject(with: payload) as? [String: Any],
                  let p = object["port"] as? Int, (1...65535).contains(p),
                  let token = object["session"] as? String,
                  token.range(of: "^[A-Za-z0-9_-]{43}$", options: .regularExpression) != nil,
                  let ready = object["ready"] as? Bool else {
                fail("Invalid service startup response", "The service handshake could not be verified."); return
            }
            port = p
            startup.removeAll()
            startupTimer?.invalidate()
            startupTimer = nil
            showWeb(port: p, token: token, modelReady: ready)
            return
        }
    }

    private func showWeb(port: Int, token: String, modelReady: Bool) {
        // Block all WebKit loads except this exact per-launch loopback endpoint.
        // The service additionally enforces CSP and a private session header.
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        config.preferences.javaScriptCanOpenWindowsAutomatically = false
        let script = "Object.defineProperty(window,'__SAFEREPORT_DESKTOP_SESSION__',{value:'\(token)',writable:false,configurable:false});"
        config.userContentController.addUserScript(WKUserScript(source: script, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        config.userContentController.add(self, name: "safeReportExport")
        let rules: [[String: Any]] = [
            ["trigger": ["url-filter": ".*"], "action": ["type": "block"]],
            ["trigger": ["url-filter": "^http://127[.]0[.]0[.]1:\(port)/"], "action": ["type": "ignore-previous-rules"]]
        ]
        guard let encoded = try? JSONSerialization.data(withJSONObject: rules),
              let ruleText = String(data: encoded, encoding: .utf8) else {
            fail("Network restriction setup failed", "SafeReport will not open without its content rules."); return
        }
        let id = "safereport-session-\(UUID().uuidString)"
        rulesID = id
        WKContentRuleListStore.default().compileContentRuleList(forIdentifier: id, encodedContentRuleList: ruleText) { [weak self] list, _ in
            DispatchQueue.main.async {
                guard let self = self, !self.stopping else { return }
                guard let list = list, let url = URL(string: "http://127.0.0.1:\(port)/") else {
                    self.fail("Network restriction setup failed", "SafeReport will not open without its content rules."); return
                }
                config.userContentController.add(list)
                let view = WKWebView(frame: .zero, configuration: config)
                view.navigationDelegate = self
                view.uiDelegate = self
                self.web = view
                self.window.contentView = view
                view.load(URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData))
                if !modelReady {
                    // Keep Hybrid selected; user must explicitly choose Standard.
                    let alert = NSAlert()
                    alert.messageText = "Local transformer unavailable"
                    alert.informativeText = "Check the provisioned model and manifest. Standard mode is available only if you explicitly select it. Fictional data only."
                    alert.beginSheetModal(for: self.window)
                }
            }
        }
    }

    private func allowed(_ url: URL?) -> Bool {
        guard let url = url, let port = port else { return false }
        return url.scheme == "http" && url.host == "127.0.0.1" && url.port == port &&
            url.user == nil && url.password == nil && url.query == nil &&
            (url.path.isEmpty || url.path == "/" || url.path == "/index.html")
    }
    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        decisionHandler(navigationAction.targetFrame?.isMainFrame == true && allowed(navigationAction.request.url) ? .allow : .cancel)
    }
    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        decisionHandler(navigationResponse.isForMainFrame && allowed(navigationResponse.response.url) ? .allow : .cancel)
    }
    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        fail("Cannot open local application", "The local WebKit view did not load. Close and rebuild or relaunch.")
    }
    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        fail("Application view stopped", "Close and relaunch SafeReport. Unsaved in-memory work is not recoverable.")
    }
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? { nil }

    // The page sends a snapshot only after exact recheck + acknowledgment.
    // Accept only the main-frame message from the active session's origin.
    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        let origin = message.frameInfo.securityOrigin
        guard !stopping, message.name == "safeReportExport", message.frameInfo.isMainFrame,
              origin.protocol == "http", origin.host == "127.0.0.1", origin.port == port,
              message.webView === web,
              let body = message.body as? [String: Any], body.count == 2,
              let action = body["action"] as? String, let text = body["text"] as? String,
              !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, text.utf8.count <= 65536 else { return }
        if action == "copy" {
            NSPasteboard.general.clearContents()
            if NSPasteboard.general.setString(text, forType: .string) {
                web?.evaluateJavaScript("window.dispatchEvent(new Event('safereport-copied'))", completionHandler: nil)
            } else { notice("Copy failed", "The clipboard could not be updated.") }
        } else if action == "save" {
            let panel = NSSavePanel()
            panel.allowedContentTypes = [.plainText]
            panel.nameFieldStringValue = "safereport-fictional.txt"
            panel.message = "Exported text is not encrypted and copies may persist."
            panel.beginSheetModal(for: window) { [weak self] response in
                guard response == .OK, let url = panel.url else { return }
                do { try text.write(to: url, atomically: true, encoding: .utf8) }
                catch { self?.notice("Save failed", "The file could not be written.") }
            }
        }
    }
    private func notice(_ title: String, _ detail: String) {
        let alert = NSAlert()
        alert.messageText = title
        alert.informativeText = detail
        alert.runModal()
    }
    private func fail(_ title: String, _ detail: String) {
        guard !stopping else { return }
        stop()
        notice(title, detail)
        NSApp.terminate(nil)
    }
    private func stop() {
        stopping = true
        startupTimer?.invalidate()
        web?.stopLoading()
        web?.configuration.userContentController.removeScriptMessageHandler(forName: "safeReportExport")
        output?.fileHandleForReading.readabilityHandler = nil
        try? keepAlive?.fileHandleForWriting.close()
        if service?.isRunning == true { service?.terminate() }
        if let id = rulesID { WKContentRuleListStore.default().removeContentRuleList(forIdentifier: id) { _ in } }
    }
    func applicationWillTerminate(_ notification: Notification) { stop() }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}
let app = NSApplication.shared
let desktop = Desktop()
app.setActivationPolicy(.regular)
app.delegate = desktop
app.run()
