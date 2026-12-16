// HubSoft Engine, modified from Atelier, 2026-12-16. GPL-3.0-only.
import SwiftUI
import AtelierCore
import CertKit
import InstallKit

struct HorizonView: View {
    let items: [LibraryItem]
    @Binding var tab: RootView.Page
    @State private var renewing = false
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
            List {
                Section("Horizon • iOS") {
                    Label(RouteASetup.shared.isPaired ? "Dispositivo associato" : "Associazione necessaria",
                          systemImage: RouteASetup.shared.isPaired ? "checkmark.circle.fill" : "iphone")
                    NavigationLink("Associazione e connessione") { InstallSetupView() }
                    NavigationLink("Account Apple e certificati") { CertificatesView() }
                    LabeledContent("Rete", value: connection)
                    Button(RouteASetup.shared.isCheckingAgain ? "Verifica in corso…" : "Verifica connessione") {
                        Task { await RouteASetup.shared.checkAgain() }
                    }.disabled(RouteASetup.shared.isCheckingAgain)
                    NavigationLink("Diagnostica") { CheckupView() }
                }
                Section("Applicazioni") {
                    Button("Apri Aura Music nel catalogo") {
                        StoreLinks.shared.open(URL(string: "atelier://viewapp?bundleid=europee.aura.horizon.ios&source=https%3A%2F%2Fryzn-eu.github.io%2Fhubsoft-ios%2Fsource.json")!)
                    }
                    Button("Sfoglia il catalogo") { tab = .browse }
                    Link("Apri HubSoft sul web", destination: URL(string: "https://ryzn-eu.github.io/hubsoft-ios/")!)
                }
                Section {
                    if items.filter({ service.canRenew($0) }).isEmpty {
                        Text("Nessun profilo personale gestibile. Aggiungi l’account usato per la firma e controlla la libreria.")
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
                    Button("Libreria e rinnovo manuale") { tab = .library }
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
