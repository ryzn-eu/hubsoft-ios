// HubSoft Engine, modified from Atelier, 2026-12-16. GPL-3.0-only.
import SwiftUI
import AtelierCore
import CertKit
import InstallKit
import WebKit
import UserNotifications

struct HorizonView: View {
    let items: [LibraryItem]
    @Binding var tab: RootView.Page
    @State private var renewing = false
    @State private var showingTools = false
    @State private var notificationStatus = ""
    private var service: ProfileRenewals { ProfileRenewals.shared }

    private var connection: String {
        switch RouteASetup.shared.network {
        case .some(.ready): return "Servizio iOS raggiungibile"
        case .some(.vpnOff): return "Tunnel locale disattivato"
        case .some(.noWiFi): return "Connettiti al Wi-Fi"
        case .some(.unreachable): return "Servizio iOS non raggiungibile"
        case nil: return "Connessione da verificare"
        }
    }

    var body: some View {
        NavigationStack {
            HorizonStorePage { tab = .library }
                .navigationTitle("Horizon Store")
                .navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .topBarTrailing) {
                        Button { showingTools = true } label: {
                            Label("Configura Engine", systemImage: "gearshape")
                        }
                    }
                }
        }
        .sheet(isPresented: $showingTools) { dashboard }
    }

    private var dashboard: some View {
        NavigationStack {
            List {
                Section("Horizon • iOS") {
                    Label(RouteASetup.shared.isPaired ? "Dispositivo associato" : "Associazione necessaria",
                          systemImage: RouteASetup.shared.isPaired ? "checkmark.circle.fill" : "iphone")
                    NavigationLink("Configurazione guidata") { InstallSetupView() }
                    NavigationLink("Account Apple") { CertificatesView() }
                    LabeledContent("Rete", value: connection)
                    Button(RouteASetup.shared.isCheckingAgain ? "Verifica in corso…" : "Verifica connessione") {
                        Task { await RouteASetup.shared.checkAgain() }
                    }.disabled(RouteASetup.shared.isCheckingAgain)
                    NavigationLink("Diagnostica") { CheckupView() }
                }
                Section("Applicazioni") {
                    Button("Attiva notifiche aggiornamenti") {
                        Task {
                            let granted = (try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge])) == true
                            if granted { UserDefaults.standard.set(true, forKey: UpdateChecks.notifyUpdatesKey) }
                            notificationStatus = granted ? "Avvisi attivi per le app installate." : "Puoi consentire le notifiche dalle Impostazioni di iOS."
                        }
                    }
                    if !notificationStatus.isEmpty { Text(notificationStatus).font(.footnote) }
                    Button("Apri Aura Music nel catalogo") {
                        StoreLinks.shared.open(URL(string: "atelier://viewapp?bundleid=europee.aura.horizon.ios&source=https%3A%2F%2Fryzn-eu.github.io%2Fhubsoft-ios%2Fsource.json")!)
                    }
                    Button("Sfoglia il catalogo") { showingTools = false; tab = .browse }
                    Link("Apri HubSoft sul web", destination: URL(string: "https://ryzn-eu.github.io/hubsoft-ios/")!)
                }
                Section {
                    if items.filter({ service.canRenew($0) }).isEmpty {
                        Text("Nessun profilo personale gestibile. Usa l’account della prima firma e controlla la libreria.")
                    }
                    ForEach(items) { item in
                        if service.canRenew(item), let profile = item.appProfile, let account = item.appleID {
                            VStack(alignment: .leading, spacing: 6) {
                                Text(item.install.name).font(.headline)
                                Text("Scadenza: " + profile.expires.formatted())
                                Text("Rinnovo previsto da: " + ProfileRenewals.date(toRenew: profile, of: account, isOwn: item.isOwn).formatted())
                                    .font(.footnote).foregroundStyle(.secondary)
                                if service.renewing.contains(item.install.bundleID) {
                                    ProgressView("Rinnovo in corso")
                                } else if service.problems[item.install.bundleID] != nil {
                                    Label("Controlla il problema in Libreria", systemImage: "exclamationmark.triangle")
                                        .foregroundStyle(.orange)
                                }
                            }
                        }
                    }
                    Button(renewing ? "Verifica in corso…" : "Controlla i rinnovi in scadenza") {
                        renewing = true
                        Task {
                            await service.renewDue(.user)
                            renewing = false
                            tab = .library
                        }
                    }.disabled(renewing || !service.renewing.isEmpty || !items.contains { service.canRenew($0) })
                    Button("Libreria e rinnovo manuale") { showingTools = false; tab = .library }
                } header: {
                    Text("Profili di firma")
                } footer: {
                    Text("Il motore tenta il rinnovo all’apertura e quando iOS concede tempo in background. Mantieni disponibile la connessione locale e verifica la nuova data dopo il rinnovo.")
                }
                Section {
                    Link("Codice sorgente e licenza", destination: URL(string: "https://github.com/ryzn-eu/hubsoft-ios/tree/main/native")!)
                    Text("HubSoft Engine 0.1 • versione sperimentale basata su Atelier 0.8.1 alpha. GPL-3.0-only. Alcune schermate sono in inglese.")
                        .font(.footnote).foregroundStyle(.secondary)
                }
            }.navigationTitle("HubSoft")
        }
    }
}

private struct HorizonStorePage: UIViewRepresentable {
    let openUpdates: () -> Void
    private static let store = URL(string: "https://ryzn-eu.github.io/hubsoft-ios/")!

    func makeCoordinator() -> Coordinator { Coordinator(openUpdates: openUpdates) }

    func makeUIView(context: Context) -> WKWebView {
        let view = WKWebView()
        view.navigationDelegate = context.coordinator
        view.load(URLRequest(url: Self.store))
        return view
    }

    func updateUIView(_ uiView: WKWebView, context: Context) {}

    @MainActor
    final class Coordinator: NSObject, WKNavigationDelegate {
        let openUpdates: () -> Void

        init(openUpdates: @escaping () -> Void) { self.openUpdates = openUpdates }

        func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction) async -> WKNavigationActionPolicy {
            guard let url = action.request.url else { return .cancel }
            switch url.absoluteString {
            case "hubsoftengine://aura":
                StoreLinks.shared.open(URL(string: "atelier://viewapp?bundleid=europee.aura.horizon.ios&source=https%3A%2F%2Fryzn-eu.github.io%2Fhubsoft-ios%2Fsource.json")!)
            case "hubsoftengine://dashboard", "hubsoftengine://updates":
                openUpdates()
            default:
                if url.scheme == "https" && url.host == HorizonStorePage.store.host
                    && url.path.hasPrefix(HorizonStorePage.store.path) && url.lastPathComponent != "setup.html" {
                    return .allow
                }
                if action.navigationType == .linkActivated && url.scheme == "https" {
                    await UIApplication.shared.open(url)
                }
            }
            return .cancel
        }
    }
}
