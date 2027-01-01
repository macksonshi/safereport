import AppKit
import WebKit
import UniformTypeIdentifiers
import Foundation
import CoreText
import CoreGraphics

// Native candidate: an ephemeral WKWebView over a per-launch loopback service.
// The external Python environment & checkpoint are deliberately not embedded.
// Reject redirects: the report must only go to the exact operator-selected endpoint.
final class NoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse, newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) { completionHandler(nil) }
}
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
    private var setupProcess: Process?
    private var clipboardStamp: Int?
    private var uiLanguage: String = { let value=UserDefaults.standard.string(forKey:"uiLanguage") ?? "en";return ["en","fr","sw"].contains(value) ? value:"en" }()
    private var runtime: URL {
        FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent(".safereport-ai/bin/python")
    }
    private var runtimeExists: Bool { FileManager.default.isExecutableFile(atPath: runtime.path) }
    private func tr(_ en: String, _ fr: String, _ sw: String) -> String {
        uiLanguage == "fr" ? fr : (uiLanguage == "sw" ? sw : en)
    }
    private let status = NSTextField(labelWithString: "Checking the local runtime and model…")

    func applicationDidFinishLaunching(_ notification: Notification) {
        let appMenu = NSMenu()
        let setupItem = appMenu.addItem(withTitle: "Setup & Diagnostics…", action: #selector(requestSetup(_:)), keyEquivalent: "")
        setupItem.target = self
        let endItem = appMenu.addItem(withTitle: "End session…", action: #selector(endSession(_:)), keyEquivalent: "")
        endItem.target = self
        let clearItem = appMenu.addItem(withTitle: "Clear SafeReport clipboard…", action: #selector(clearClipboard(_:)), keyEquivalent: "")
        clearItem.target = self
        appMenu.addItem(.separator())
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
        welcome()
    }

    // UI language is the only user preference persisted by the launcher.
    private func welcome() {
        let alert = NSAlert()
        alert.messageText = "SafeReport · Vijana Africa"
        alert.informativeText = "Experimental privacy review for fictional data only. Choose your language. Local AI requires a compatible runtime and verified model files."
        let languages = NSPopUpButton(frame: NSRect(x: 0, y: 0, width: 250, height: 30))
        languages.addItems(withTitles: ["English", "Français", "Kiswahili"])
        languages.selectItem(at: ["en","fr","sw"].firstIndex(of: uiLanguage) ?? 0)
        alert.accessoryView = languages
        alert.addButton(withTitle: runtimeExists ? "Open SafeReport" : "Set up SafeReport")
        alert.addButton(withTitle: "Setup & Diagnostics")
        alert.addButton(withTitle: "Quit")
        let response = alert.runModal()
        uiLanguage = ["en","fr","sw"][max(0,languages.indexOfSelectedItem)]
        UserDefaults.standard.set(uiLanguage,forKey:"uiLanguage")
        if response == .alertThirdButtonReturn { NSApp.terminate(nil); return }
        if response == .alertSecondButtonReturn || !runtimeExists { setup() }
        else { launch() }
    }
    private func choice(_ title: String, _ detail: String, _ buttons: [String]) -> Int {
        let a = NSAlert()
        a.messageText = title
        a.informativeText = detail
        for b in buttons { a.addButton(withTitle:b) }
        return a.runModal().rawValue - NSApplication.ModalResponse.alertFirstButtonReturn.rawValue
    }
    private func basePython() -> URL? {
        for p in ["/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12",
                  "/opt/homebrew/bin/python3.12","/usr/local/bin/python3.12"] {
            if FileManager.default.isExecutableFile(atPath:p) { return URL(fileURLWithPath:p) }
        }
        return nil
    }
    private func cleanEnvironment() -> [String:String] {
        var e=ProcessInfo.processInfo.environment
        for k in Array(e.keys) where k.hasPrefix("PYTHON") || k.hasPrefix("PIP_") || k.hasPrefix("HF_") || k.hasPrefix("HUGGINGFACE_") ||
                ["http_proxy","https_proxy","all_proxy","no_proxy"].contains(k.lowercased()) { e.removeValue(forKey:k) }
        e["PYTHONNOUSERSITE"]="1";e["PYTHONDONTWRITEBYTECODE"]="1"
        e["HF_HUB_OFFLINE"]="1";e["TRANSFORMERS_OFFLINE"]="1";e["PIP_NO_INDEX"]="1"
        return e
    }
    private func setup() {
        guard !stopping else { return }
        if runtimeExists {
            runSetup(python:runtime,args:["diagnostics"],label:tr("Checking local files…","Vérification des fichiers…","Inakagua faili za ndani…")) { [weak self] ok,data in
                guard let self=self else{return}
                let report=(try? JSONSerialization.jsonObject(with:data)) as? [String:Any] ?? [:]
                let version=report["python"] as? String ?? "unknown"
                let packages=report["packages_present"] as? Bool == true
                let state=report["model"] as? String ?? "unknown"
                let modelText = state == "integrity_verified" ? self.tr("Manifest matched","Manifeste vérifié","Orodha imethibitishwa") :
                    state == "missing" ? self.tr("Not installed","Non installé","Haijasakinishwa") : self.tr("Check required","Vérification nécessaire","Ukaguzi unahitajika")
                let writerState=report["writer"] as? String ?? "missing"
                let info=self.tr("Python: ","Python : ","Python: ")+version+"\n"+self.tr("AI packages: ","Paquets IA : ","Vifurushi vya AI: ")+(packages ? self.tr("Present","Présents","Vipo") : self.tr("Missing","Manquants","Havipo"))+"\n"+self.tr("Model: ","Modèle : ","Modeli: ")+modelText+"\n"+self.tr("Report writer: ","Rédaction IA : ","Mwandishi wa AI: ")+(writerState=="integrity_verified" ? self.tr("Manifest matched","Manifeste vérifié","Orodha imethibitishwa") : self.tr("Not installed or check required","Non installé ou vérification requise","Haijasakinishwa au inahitaji ukaguzi"))+"\n\n"+self.tr("Local manifest equality is not publisher authentication. Only fictional reports.","L’égalité du manifeste local ne garantit pas l’origine. Rapports fictifs uniquement.","Ulinganifu wa orodha ya ndani si uthibitisho wa chanzo. Ripoti za kubuni pekee.")
                if !ok { self.notice(self.tr("Diagnostics unavailable","Diagnostic indisponible","Uchunguzi haupatikani"), self.tr("The local runtime could not be checked.","Le moteur local n’a pas pu être vérifié.","Huduma ya ndani haikuweza kukaguliwa.")) }
                let n=self.choice(self.tr("Local setup & diagnostics","Configuration et diagnostic","Usanidi na uchunguzi"),info,
                 [self.tr("Open SafeReport","Ouvrir SafeReport","Fungua SafeReport"),self.tr("Import AI dependency pack…","Importer les dépendances IA…","Ingiza vifurushi vya AI…"),self.tr("Import offline model…","Importer le modèle hors ligne…","Ingiza modeli ya nje ya mtandao…"),self.tr("Import optional AI writer…","Importer le modèle de rédaction…","Ingiza modeli ya uandishi…"),self.tr("Download optional AI writer…","Télécharger le modèle de rédaction…","Pakua modeli ya uandishi…"),self.tr("Quit","Quitter","Ondoka")])
                if n==0 { self.launch() }
                else if n==1 { self.choosePack(model:false) }
                else if n==2 { self.choosePack(model:true) }
                else if n==3 { self.choosePack(model:true,writer:true) }
                else if n==4 { self.downloadWriter() }
                else { NSApp.terminate(nil) }
            }
        } else if let python=basePython() {
            let n=choice(tr("Create local runtime","Créer le moteur local","Unda huduma ya ndani"),
             tr("Python 3.12 was found. SafeReport can create its own local environment without downloading anything. This does not install the AI model.","Python 3.12 est disponible. SafeReport peut créer un environnement local sans téléchargement. Le modèle IA n’est pas installé.","Python 3.12 imepatikana. SafeReport inaweza kuunda mazingira bila kupakua. Haisakinishi modeli ya AI."),
             [tr("Create runtime","Créer le moteur","Unda huduma"),tr("Quit","Quitter","Ondoka")])
            if n==0 { runSetup(python:python,args:["create-runtime"],label:tr("Creating local runtime…","Création du moteur local…","Inaunda huduma ya ndani…")) { [weak self] ok,_ in
                guard let self=self else{return}
                if ok { self.setup() } else { self.notice("Setup failed","An existing or unsupported runtime was not overwritten. Reopen after checking the Python installation.");NSApp.terminate(nil) }
            }} else { NSApp.terminate(nil) }
        } else {
            let n=choice(tr("Install Python 3.12","Installer Python 3.12","Sakinisha Python 3.12"),
             tr("Open Python’s official macOS downloads page in your browser. Install the Python 3.12 macOS installer, then return here and choose Check again. SafeReport does not fetch or install a runtime silently.","Ouvrez la page officielle de Python pour macOS. Installez Python 3.12 puis revenez et vérifiez à nouveau. Aucun téléchargement automatique.","Fungua ukurasa rasmi wa Python wa macOS. Sakinisha Python 3.12 kisha rudi na ukague tena. Hakuna upakuaji wa moja kwa moja."),
             [tr("Open official Python page","Ouvrir la page officielle","Fungua ukurasa rasmi"),tr("Check again","Vérifier à nouveau","Kagua tena"),tr("Quit","Quitter","Ondoka")])
            if n==0 {
                if let url=URL(string:"https://www.python.org/downloads/macos/") { NSWorkspace.shared.open(url) }
                let next=choice(tr("After installing Python","Après installation de Python","Baada ya kusakinisha Python"),
                    tr("Complete the installer outside SafeReport, then check again.","Terminez l’installation puis vérifiez à nouveau.","Maliza kisakinishi kisha kagua tena."),
                    [tr("Check again","Vérifier à nouveau","Kagua tena"),tr("Quit","Quitter","Ondoka")])
                if next==0 { setup() } else { NSApp.terminate(nil) }
            } else if n==1 { setup() } else { NSApp.terminate(nil) }
        }
    }
    private func choosePack(model:Bool,writer:Bool=false) {
        let n=choice(model ? tr("Import reviewed offline model","Importer le modèle hors ligne vérifié","Ingiza modeli iliyokaguliwa") :
                    tr("Import reviewed dependency pack","Importer les dépendances vérifiées","Ingiza vifurushi vilivyokaguliwa"),
             writer ? tr("Select a reviewed local writer pack containing report-writer and report-writer.manifest.json. Confirm the license and manifest source. AI drafts can be inaccurate.","Sélectionnez le paquet report-writer et son manifeste. Confirmez la licence et la source. Les brouillons peuvent être inexacts.","Chagua kifurushi report-writer na orodha yake. Thibitisha leseni na chanzo. Rasimu zinaweza kuwa na makosa.") : model ? tr("Select a folder containing afroxlmr-large and afroxlmr-large.manifest.json. Confirm you reviewed the license and trust the source of the manifest. The model is copied locally and verified; no report data is sent anywhere.",
                       "Sélectionnez le dossier contenant afroxlmr-large et son manifeste. Confirmez la vérification de la licence et de la source. Le modèle est copié localement et vérifié.",
                       "Chagua folda yenye modeli na orodha yake. Thibitisha ukaguzi wa leseni na chanzo. Modeli inanakiliwa na kukaguliwa ndani.") :
                      tr("Select a trusted folder containing requirements.lock and wheelhouse/. Exact pins and hashes are required. Packages are installed without internet access. Existing AI dependencies may be changed; use only a pack reviewed by the maintainer.",
                         "Choisissez un dossier fiable contenant requirements.lock et wheelhouse/. Versions et hachages sont obligatoires. Installation sans internet.",
                         "Chagua folda inayoaminika yenye requirements.lock na wheelhouse/. Matoleo na hash zinahitajika. Hakuna mtandao."),
             [tr("I have reviewed the pack","J’ai vérifié le paquet","Nimekagua kifurushi"),tr("Cancel","Annuler","Ghairi")])
        guard n==0 else { setup();return }
        let picker=NSOpenPanel()
        picker.canChooseDirectories=true;picker.canChooseFiles=false;picker.allowsMultipleSelection=false
        guard picker.runModal() == .OK,let url=picker.url else { setup();return }
        var args=[writer ? "import-writer" : model ? "import-model":"install-wheels",url.path]
        if model { args.append("--license-reviewed") }
        runSetup(python:runtime,args:args,label:tr("Importing and verifying local files…","Importation et vérification des fichiers…","Inaingiza na kukagua faili za ndani…")) { [weak self] ok,_ in
            guard let self=self else{return}
            if !ok { self.notice(self.tr("Import failed","Échec de l’importation","Uingizaji umeshindwa"),self.tr("Check pack structure, hashes, compatible wheels, and existing destinations. Existing model files are not replaced automatically.","Vérifiez la structure, les hachages et les destinations. Le modèle existant n’est pas remplacé.","Kagua muundo, hash na mafaili yaliyopo. Modeli iliyopo haibadilishwi.") ) }
            self.setup()
        }
    }
    private func downloadWriter() {
        let n=choice(tr("Optional local AI writer","Rédaction IA locale facultative","Mwandishi wa AI wa ndani"),
          tr("This setup-only download connects to Hugging Face for about 1 GB of pinned Qwen2.5-0.5B-Instruct model files. No report is open or transmitted. Review the upstream Apache 2.0 license and model limitations. At least 4 GB free disk space recommended. Never assume AI output is factual.",
             "Ce téléchargement de configuration contacte Hugging Face pour environ 1 Go de fichiers du modèle Qwen2.5-0.5B-Instruct. Aucun rapport n’est ouvert ou envoyé. Vérifiez la licence Apache 2.0 et les limites du modèle. Prévoyez 4 Go d’espace libre.",
             "Upakuaji huu wa usanidi unaunganisha Hugging Face kwa takriban GB 1 za faili za modeli Qwen2.5-0.5B-Instruct. Hakuna ripoti inayotumwa. Kagua leseni Apache 2.0 na mipaka ya modeli. Nafasi ya GB 4 inapendekezwa."),
          [tr("Review license and model","Consulter licence et modèle","Kagua leseni na modeli"),tr("I reviewed it — download","J’ai vérifié — télécharger","Nimekagua — pakua"),tr("Cancel","Annuler","Ghairi")])
        if n==0 {
            if let url=URL(string:"https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/7ae557604adf67be50417f59c2c2f167def9a775") {NSWorkspace.shared.open(url)}
            downloadWriter();return
        }
        guard n==1 else {setup();return}
        runSetup(python:runtime,args:["download-writer","--license-reviewed"],label:tr("Downloading and verifying optional writer…","Téléchargement et vérification du modèle…","Inapakua na kukagua modeli…")) { [weak self] ok,_ in
            guard let self=self else{return}
            if !ok {self.notice(self.tr("Writer setup failed","Échec de la configuration","Usanidi umeshindwa"),self.tr("Check connectivity, disk space, existing model files and AI dependencies. Nothing was overwritten.","Vérifiez la connexion, l’espace disque et les dépendances. Aucun modèle existant n’a été remplacé.","Kagua muunganisho, nafasi na vifurushi. Hakuna faili iliyobadilishwa."))}
            self.setup()
        }
    }
    private func runSetup(python:URL,args:[String],label:String, completion:@escaping (Bool,Data)->Void) {
        guard let script=Bundle.main.resourceURL?.appendingPathComponent("app/advanced/setup_runtime.py"),
              FileManager.default.fileExists(atPath:script.path) else { completion(false,Data());return }
        status.stringValue=label
        let p=Process(), pipe=Pipe()
        p.executableURL=python;p.arguments=["-u",script.path]+args
        var environment=cleanEnvironment()
        if args.first=="download-writer" {
            environment.removeValue(forKey:"HF_HUB_OFFLINE")
            environment.removeValue(forKey:"TRANSFORMERS_OFFLINE")
            environment["HF_HUB_DISABLE_TELEMETRY"]="1"
            environment["HF_HUB_DISABLE_IMPLICIT_TOKEN"]="1"
            environment["HF_HUB_DISABLE_PROGRESS_BARS"]="1"
        }
        p.environment=environment
        p.standardInput=FileHandle.nullDevice;p.standardOutput=pipe;p.standardError=FileHandle.nullDevice
        setupProcess=p
        p.terminationHandler={ [weak self] child in
            let data=pipe.fileHandleForReading.readDataToEndOfFile()
            DispatchQueue.main.async {
                guard let self=self,!self.stopping else{return}
                self.setupProcess=nil
                completion(child.terminationStatus==0,data)
            }
        }
        do { try p.run();try? pipe.fileHandleForWriting.close() } catch { setupProcess=nil;completion(false,Data()) }
    }
    @objc private func requestSetup(_ sender:Any?) {
        guard setupProcess?.isRunning != true else{return}
        if service?.isRunning == true {
            if choice(tr("End current session?","Terminer la session ?","Maliza kipindi?"),tr("Setup requires closing this session. Unsaved work will be lost. Relaunch SafeReport and choose Setup & Diagnostics.","La configuration nécessite de fermer la session. Les données non enregistrées seront perdues.","Usanidi unahitaji kufunga kipindi. Kazi isiyohifadhiwa itapotea."),[tr("Quit session","Quitter la session","Maliza kipindi"),tr("Cancel","Annuler","Ghairi")])==0 { NSApp.terminate(nil) }
        } else { setup() }
    }
    @objc private func endSession(_ sender:Any?) {
        if choice(tr("End session?","Terminer la session ?","Maliza kipindi?"),tr("Unsaved work will be discarded. Saved files and clipboard copies may persist. This is not secure erasure.","Les données non enregistrées seront perdues. Les fichiers et copies peuvent persister.","Kazi isiyohifadhiwa itafutwa. Faili na nakala zinaweza kubaki."),[tr("End and quit","Terminer et quitter","Maliza na ondoka"),tr("Cancel","Annuler","Ghairi")])==0{NSApp.terminate(nil)}
    }
    @objc private func clearClipboard(_ sender:Any?) {
        let pb=NSPasteboard.general
        guard let stamp=clipboardStamp,pb.changeCount==stamp else {
            notice(tr("Clipboard unchanged","Presse-papiers inchangé","Ubao wa kunakili haujabadilishwa"),tr("No current clipboard content is tracked as a SafeReport copy.","Aucun contenu actuel n’est identifié comme copie SafeReport.","Hakuna nakala ya SafeReport inayofuatiliwa."));return
        }
        if choice(tr("Clear SafeReport copy?","Effacer la copie SafeReport ?","Futa nakala ya SafeReport?"),tr("Only the current clipboard will be cleared. Synced or saved copies may persist.","Seul le presse-papiers actuel sera effacé. Les copies peuvent persister.","Ubao wa kunakili pekee utafutwa. Nakala nyingine zinaweza kubaki."),[tr("Clear","Effacer","Futa"),tr("Cancel","Annuler","Ghairi")])==0 {
            if pb.changeCount==stamp {pb.clearContents();clipboardStamp=nil}
        }
    }
    func applicationShouldTerminate(_ sender:NSApplication)->NSApplication.TerminateReply {
        if setupProcess?.isRunning==true { notice("Setup in progress","Please wait for setup to finish before quitting.");return .terminateCancel }
        return .terminateNow
    }

    private func launch() {
        let python = runtime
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
        var environment = cleanEnvironment()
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
        let script = "Object.defineProperty(window,'__SAFEREPORT_DESKTOP_SESSION__',{value:'\(token)',writable:false,configurable:false});Object.defineProperty(window,'__SAFEREPORT_DESKTOP_LANGUAGE__',{value:'\(uiLanguage)',writable:false,configurable:false});"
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
              !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, text.utf8.count <= 262144 else { return }
        if action == "copy" {
            NSPasteboard.general.clearContents()
            if NSPasteboard.general.setString(text, forType: .string) {
                clipboardStamp=NSPasteboard.general.changeCount
                web?.evaluateJavaScript("window.dispatchEvent(new Event('safereport-copied'))", completionHandler: nil)
            } else { notice("Copy failed", "The clipboard could not be updated.") }
        } else if action == "submit-reviewed" {
            submitReviewed(text)
        } else if action == "save" || ["save-json","save-csv","save-md","save-txt","save-docx","save-pdf"].contains(action) {
            let ext = action == "save" ? "txt" : String(action.dropFirst(5))
            let panel = NSSavePanel()
            panel.allowedContentTypes = [UTType(filenameExtension:ext) ?? .data]
            panel.nameFieldStringValue = action == "save" ? "safereport-fictional.txt" : "safereport-fictional-incident."+ext
            panel.message = "Exported files are not encrypted and copies may persist."
            panel.beginSheetModal(for: window) { [weak self] response in
                guard response == .OK, let url = panel.url else { return }
                do {
                    if ext == "docx" {
                        guard let bytes=Data(base64Encoded:text),bytes.count<196608,bytes.starts(with:[0x50,0x4b,0x03,0x04]) else { throw CocoaError(.fileWriteInapplicableStringEncoding) }
                        try bytes.write(to:url,options:.atomic)
                    } else if ext == "pdf" {
                        guard let bytes=self?.makePDF(text) else {throw CocoaError(.fileWriteUnknown)}
                        try bytes.write(to:url,options:.atomic)
                    } else { try text.write(to:url,atomically:true,encoding:.utf8) }
                } catch { self?.notice("Save failed", "The file could not be written.") }
            }
        }
    }
    private func submitReviewed(_ text:String) {
        guard text.utf8.count<=65536,let raw=text.data(using:.utf8),
              let obj=(try? JSONSerialization.jsonObject(with:raw)) as? [String:Any],
              obj["schema"] as? String == "org.vijanaafrica.safereport.incident.v2",
              obj["synthetic"] as? Bool == true else {return}
        let a=NSAlert()
        a.messageText=tr("Submit fictional incident online?","Envoyer un incident fictif en ligne ?","Tuma tukio la kubuni mtandaoni?")
        a.informativeText=tr("Only this reviewed JSON will be transmitted. The recipient and network may learn your IP address and timing. Verify the intake address through a trusted channel. No automatic submission, no emergency response.","Seul ce JSON vérifié sera transmis. Le destinataire et le réseau peuvent connaître votre adresse IP et l’heure. Vérifiez l’adresse par un canal fiable. Aucun envoi automatique.","JSON hii iliyokaguliwa pekee itatumwa. Mpokeaji na mtandao wanaweza kujua anwani ya IP na muda. Thibitisha anwani kupitia njia inayoaminika.")
        let address=NSTextField(frame:NSRect(x:0,y:44,width:360,height:24));address.placeholderString="https://…/api/incidents"
        let token=NSSecureTextField(frame:NSRect(x:0,y:8,width:360,height:24));token.placeholderString=tr("Assigned intake access token","Jeton d’accès attribué","Tokeni ya ufikiaji")
        let view=NSView(frame:NSRect(x:0,y:0,width:360,height:76));view.addSubview(address);view.addSubview(token);a.accessoryView=view
        a.addButton(withTitle:tr("Authorize transfer","Autoriser l’envoi","Idhinisha kutuma"));a.addButton(withTitle:tr("Cancel","Annuler","Ghairi"))
        guard a.runModal() == .alertFirstButtonReturn else {return}
        let credential=token.stringValue;token.stringValue=""
        guard let parts=URLComponents(string:address.stringValue),parts.scheme?.lowercased()=="https",parts.host != nil,parts.user==nil,parts.password==nil,parts.query==nil,parts.fragment==nil,parts.path=="/api/incidents",let url=parts.url,
              credential.range(of:"^[A-Za-z0-9_-]{32,256}$",options:.regularExpression) != nil else {
            notice("Invalid intake details","Use the assigned HTTPS intake endpoint ending in /api/incidents and its access token.");return
        }
        var request=URLRequest(url:url,cachePolicy:.reloadIgnoringLocalCacheData,timeoutInterval:20)
        request.httpMethod="POST";request.httpBody=raw
        request.setValue("application/json",forHTTPHeaderField:"Content-Type")
        request.setValue("Bearer "+credential,forHTTPHeaderField:"Authorization")
        let configuration=URLSessionConfiguration.ephemeral
        configuration.httpShouldSetCookies=false;configuration.httpCookieStorage=nil;configuration.urlCache=nil;configuration.urlCredentialStorage=nil
        let session=URLSession(configuration:configuration,delegate:NoRedirect(),delegateQueue:nil)
        session.dataTask(with:request) { [weak self] data,response,error in
            session.finishTasksAndInvalidate()
            let receipt:String? = {
                guard error==nil, let http=response as? HTTPURLResponse,http.statusCode==200,let data=data,data.count<4096,
                      let json=(try? JSONSerialization.jsonObject(with:data)) as? [String:Any],let value=json["receipt"] as? String,UUID(uuidString:value) != nil else {return nil}
                return value
            }()
            DispatchQueue.main.async { [weak self] in
                if let receipt=receipt {self?.notice("Intake receipt",receipt+" — submitted for review; not independently verified.")}
                else {self?.notice("Submission outcome unknown","No valid receipt received. Check the intake queue before retrying; the service deduplicates identical payloads.")}
            }
        }.resume()
    }
    private func makePDF(_ text:String) -> Data? {
        let data=NSMutableData()
        guard let consumer=CGDataConsumer(data:data as CFMutableData) else {return nil}
        var media=CGRect(x:0,y:0,width:612,height:792)
        guard let pdf=CGContext(consumer:consumer,mediaBox:&media,nil) else {return nil}
        let style=NSMutableParagraphStyle();style.lineSpacing=3
        let attributed=NSAttributedString(string:text,attributes:[.font:NSFont.systemFont(ofSize:12),.foregroundColor:NSColor.black,.paragraphStyle:style])
        let setter=CTFramesetterCreateWithAttributedString(attributed as CFAttributedString)
        let path=CGPath(rect:CGRect(x:54,y:70,width:504,height:622),transform:nil)
        let teal=NSColor(calibratedRed:0.07,green:0.31,blue:0.27,alpha:1)
        func line(_ string:String,_ x:CGFloat,_ y:CGFloat,_ size:CGFloat,_ color:NSColor,_ bold:Bool=false) {
            let attrs:[NSAttributedString.Key:Any]=[.font:bold ? NSFont.boldSystemFont(ofSize:size) : NSFont.systemFont(ofSize:size),.foregroundColor:color]
            let l=CTLineCreateWithAttributedString(NSAttributedString(string:string,attributes:attrs) as CFAttributedString)
            pdf.textMatrix = .identity
            pdf.textPosition=CGPoint(x:x,y:y)
            CTLineDraw(l,pdf)
        }
        var offset=0,pages=0
        while offset<attributed.length && pages<100 {
            pdf.beginPDFPage(nil);pdf.textMatrix = .identity
            pdf.setFillColor(teal.cgColor);pdf.fill(CGRect(x:0,y:730,width:612,height:62))
            line("SafeReport  |  VIJANA AFRICA",54,754,18,.white,true)
            line("HUMAN RIGHTS DOCUMENTATION  ·  FICTIONAL / UNVERIFIED",54,710,9,teal,true)
            pdf.setStrokeColor(teal.cgColor);pdf.setLineWidth(0.8);pdf.move(to:CGPoint(x:54,y:704));pdf.addLine(to:CGPoint(x:558,y:704));pdf.strokePath()
            line("Requires editorial review  •  Not an independently verified incident",54,43,9,teal)
            line("Page \(pages+1)",510,28,9,teal)
            let frame=CTFramesetterCreateFrame(setter,CFRange(location:offset,length:0),path,nil)
            let length=CTFrameGetVisibleStringRange(frame).length
            if length<=0 {pdf.endPDFPage();pdf.closePDF();return nil}
            CTFrameDraw(frame,pdf);pdf.endPDFPage();offset+=length;pages+=1
        }
        pdf.closePDF()
        return offset==attributed.length ? data as Data : nil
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
