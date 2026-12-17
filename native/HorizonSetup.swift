// HubSoft Engine • GPL-3.0-only
import SwiftUI
import SourceKit
import InstallKit
import CertKit

struct InstallSetupView: View {
    var welcome = false
    @Environment(\.scenePhase) private var phase
    @Environment(\.dismiss) private var dismiss
    @StateObject private var guide = HorizonGuide()
    @State private var setup = RouteASetup.shared
    @State private var pairing = PhonePairing.shared
    @State private var certificates = CertificatesModel.shared
    @AppStorage(AutoUpdates.enabledKey) private var automatic = false
    @AppStorage(RouteASetup.autoUpdatesAskedKey) private var answered = false
    @State private var refreshed = false
    @State private var confirmRemoval = false
    @State private var showLog = false
    @State private var help = false

    private var stage: HorizonStage {
        .next(pairing: pairing.isActive, paired: setup.isPaired,
              reachable: refreshed && setup.isSetUp && setup.network == .ready && setup.developerMode != false,
              signedIn: certificates.defaultAppleID != nil && certificates.signIn?.isShown != true, answered: answered || automatic)
    }

    private var frame: HorizonGuide.Frame {
        switch stage {
        case .pair:
            if pairing.isActive { return .pairing }
            return .init(label: "1 DI 5  /  ENGINE", heading: "Abbina l’iPhone", detail: "Il codice apparirà qui")
        case .connection:
            if setup.developerMode == false {
                return .init(label: "PRIVACY E SICUREZZA", heading: "Modalità sviluppatore", detail: "Attiva, riavvia e conferma su iPhone")
            }
            if setup.network == .noWiFi {
                return .init(label: "CONNESSIONE", heading: "Attiva il Wi-Fi", detail: "Collegati alla rete e torna in Engine")
            }
            if !refreshed || setup.isCheckingAgain {
                return .init(label: "HORIZON  /  CONNESSIONE", heading: "Verifica in corso", detail: "Mantieni attivi Wi-Fi e Loopback")
            }
            return .tunnel
        case .account:
            if let login = certificates.signIn {
                if login.codePrompt != nil {
                    return .init(label: "VERIFICA APPLE", heading: "Codice di Apple", detail: "Usa il codice ricevuto su un dispositivo fidato")
                }
                switch login.stage {
                case .chooseTeam: return .init(label: "ACCOUNT APPLE", heading: "Scegli il team", detail: "Usa lo stesso team della prima firma")
                case .revoke: return .init(label: "ATTENZIONE", heading: "Limite certificati", detail: "Una revoca può bloccare altre app. Se hai dubbi annulla.")
                case .working: return .init(label: "ACCOUNT APPLE", heading: "Accesso in corso", detail: "Attendi la risposta di Apple")
                case .done: return .init(label: "ACCOUNT APPLE", heading: "Accesso completato", detail: "Conferma e torna alla guida")
                case .form: break
                }
            }
            return .init(label: "3 DI 5  /  ENGINE", heading: "Accedi con Apple ID", detail: "Usa lo stesso account di a-Shell")
        case .updates:
            return .init(label: "4 DI 5  /  ENGINE", heading: "Aggiornamenti", detail: "Vuoi installarli in automatico?")
        case .ready: return .init(label: "5 DI 5  /  ENGINE", heading: "Tutto pronto", detail: "Apri Aura Music e tocca «Installa»")
        }
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                ProgressView(value: Double(stage.rawValue), total: 5)
                HorizonGuidePreview(guide: guide)
                    .aspectRatio(16/9, contentMode: .fit)
                    .accessibilityElement(children: .ignore)
                    .accessibilityLabel(frame.heading + ". " + frame.detail)
                if !guide.warning.isEmpty { Text(guide.warning).font(.footnote).foregroundStyle(.orange) }
                switch stage {
                case .pair: pairingStep
                case .connection: connectionStep
                case .account: accountStep
                case .updates: updatesStep
                case .ready: readyStep
                }
                DisclosureGroup("Serve aiuto?", isExpanded: $help) {
                    VStack(alignment: .leading, spacing: 14) {
                        if !guide.floating && !pairing.isActive {
                            Button("Mostra il riquadro") { guide.start() }
                        }
                        Text("Il riquadro si può spostare. Se hai la Dynamic Island, tienila premuta per vedere la guida durante l’abbinamento. Se non vedi il codice, torna qui senza annullare.")
                        Text("Se le Impostazioni non si aprono, vai in Privacy e sicurezza → Modalità sviluppatore. Scorri in fondo, tocca «Abbina con Atelier» e segui le richieste di iOS.")
                        if setup.isPaired && !pairing.isActive {
                            Button("Abbina di nuovo") { guide.beginPairing() }
                                .disabled(!PhonePairing.isSupported)
                            Button("Rimuovi associazione", role: .destructive) { confirmRemoval = true }
                                .confirmationDialog("Disattivare l’associazione e i rinnovi su questo iPhone?", isPresented: $confirmRemoval, titleVisibility: .visible) {
                                    Button("Rimuovi", role: .destructive) { setup.removeSetup() }
                                }
                        }
                        if !pairing.log.isEmpty {
                            DisclosureGroup("Registro di associazione", isExpanded: $showLog) {
                                Text(pairing.log.joined(separator: "\n")).font(.caption.monospaced()).textSelection(.enabled)
                            }
                        }
                    }.font(.subheadline).padding(.top, 12)
                }
            }.padding().frame(maxWidth: 520).frame(maxWidth: .infinity)
        }
        .navigationTitle("Configura Engine")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            if welcome {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Più tardi") { Welcome.shared.close() }.disabled(pairing.isActive)
                }
            }
        }
        .task { await setup.refresh(); refreshed = true; await setup.watchNetwork() }
        .onChange(of: stage) { help = false }
        .onChange(of: frame, initial: true) { _, next in
            if !pairing.isActive && phase == .active { show(next) }
        }
        .onChange(of: phase) { _, state in
            if state == .active {
                if !pairing.isActive { show(frame) }
                Task { await setup.refresh() }
            }
        }
        .onChange(of: pairing.status, initial: true) { _, state in
            if pairing.isActive {
                pairing.guide = guide
                guide.changed(state)
            } else if case .paired = state {
                Task { await setup.refresh() }
            }
        }
        .onDisappear {
            if phase == .active {
                if pairing.guide === guide && pairing.isActive { pairing.cancel() }
                guide.finish()
                SetupLiveActivity.shared.state = nil
            }
        }
    }

    private func show(_ next: HorizonGuide.Frame) {
        guide.display(next)
        guard stage == .connection, refreshed else {
            SetupLiveActivity.shared.state = nil
            return
        }
        SetupLiveActivity.shared.state = .init(title: "Engine", symbol: "wifi", tint: .blue,
            status: "2 di 5", headline: next.heading, detail: next.detail, progress: 0.4, compact: "2/5")
    }

    @ViewBuilder private var pairingStep: some View {
        if PhonePairing.isSupported {
            switch pairing.status {
            case .idle, .paired, .failed:
                if case .failed(let reason) = pairing.status {
                    Text(reason).foregroundStyle(.orange)
                    Text("Controlla Wi-Fi e accesso alla rete locale per Engine, poi riprova.")
                    Button("Permessi di Engine") { setup.openOwnSettings() }
                }
                Text("Si apriranno le Impostazioni. Tocca «Abbina con Atelier» e tieni aperto il riquadro.")
                action("Abbina iPhone") {
                    SetupLiveActivity.shared.state = nil
                    guide.beginPairing()
                }
            case .starting: ProgressView("Consenti l’accesso alla rete locale…")
            case .ready, .enterCode:
                if case .enterCode(let code) = pairing.status {
                    Text(code).font(.largeTitle.monospacedDigit().bold()).privacySensitive()
                    Text("Digita questo codice in Impostazioni. Non condividerlo.")
                } else {
                    Text("Privacy e sicurezza → Modalità sviluppatore → Abbina con Atelier.")
                }
                action("Apri Modalità sviluppatore") { guide.open(.developer) }
            }
            if pairing.isActive && !guide.floating { Button("Mostra il codice nel riquadro") { guide.start() } }
            if pairing.isActive { Button("Annulla abbinamento", role: .cancel) { pairing.cancel() } }
        } else {
            Text("L’associazione direttamente su iPhone richiede iOS 27 o successivo.")
        }
    }

    @ViewBuilder private var connectionStep: some View {
        Text("2 di 5 · Connessione").font(.headline)
        if !refreshed || setup.isCheckingAgain { ProgressView("Verifica del servizio iOS…") }
        else if setup.developerMode == false {
            Text("Apri Privacy e sicurezza → Modalità sviluppatore. Attivala, riavvia e conferma. Poi riapri Engine.")
            action("Apri Modalità sviluppatore") { guide.open(.developer) }
        } else {
            Text("Attiva il Wi-Fi e connetti Loopback in Clash Mi. Poi torna qui.")
            action("Apri Clash Mi") { guide.open(.tunnel) }
            if setup.serviceFix == .allowLocalNetwork {
                Button("Consenti rete locale in Impostazioni") { setup.openOwnSettings() }
            }
            if case .unreachable = setup.network {
                Text("Il servizio iOS non risponde. Ricollega il tunnel e riprova. Se il problema persiste, riavvia l’iPhone.")
            }
        }
        Button("Ripeti verifica") { Task { await setup.checkAgain() } }.disabled(setup.isCheckingAgain)
    }

    @ViewBuilder private var accountStep: some View {
        Text("Se Apple chiede un codice, usa quello inviato al tuo dispositivo fidato.")
        if !certificates.appleIDs.isEmpty {
            NavigationLink("Seleziona un account per le installazioni") { CertificatesView() }
        }
        action("Accedi con account Apple") { guide.start(); certificates.beginSignIn() }
    }

    @ViewBuilder private var updatesStep: some View {
        Text("Per gli aggiornamenti, metti l’iPhone in carica e lascia attivi Wi-Fi e Loopback.")
        Text("Engine prova a rinnovare la firma anche se scegli «Non ora».")
        action("Attiva aggiornamenti automatici") { AutoUpdates.setEnabled(true); answered = true }
        Button("Non ora") { answered = true }
    }

    @ViewBuilder private var readyStep: some View {
        Text("Verifica che la fonte sia Horizon HubSoft. Ritrovi le scadenze in Libreria.")
        if welcome {
            action("Apri Aura Music") {
                Welcome.shared.close()
                Task {
                    try? await Task.sleep(for: .milliseconds(500))
                    StoreLinks.shared.open(URL(string: "atelier://viewapp?bundleid=europee.aura.horizon.ios&source=https%3A%2F%2Fryzn-eu.github.io%2Fhubsoft-ios%2Fsource.json")!)
                }
            }
            Button("Vai al pannello Horizon") { Welcome.shared.close() }
        } else { action("Fine") { dismiss() } }
    }

    private func action(_ label: String, run: @escaping () -> Void) -> some View {
        Button(action: run) { Text(label).frame(maxWidth: .infinity) }
            .buttonStyle(.borderedProminent).controlSize(.large)
    }
}

struct TrustGuide: View {
    @StateObject private var guide = HorizonGuide()
    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HorizonGuidePreview(guide: guide).aspectRatio(16/9, contentMode: .fit).accessibilityHidden(true)
            Button("Apri VPN e gestione dispositivo con PiP") { guide.open(.management) }
                .buttonStyle(.borderedProminent)
            if !guide.warning.isEmpty { Text(guide.warning).font(.footnote) }
        }
        .onAppear { guide.display(.trust) }
        .onDisappear { guide.finish() }
    }
}
