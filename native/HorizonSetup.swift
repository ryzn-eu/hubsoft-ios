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

    private var stage: HorizonStage {
        .next(pairing: pairing.isActive, paired: setup.isPaired,
              reachable: refreshed && setup.isSetUp && setup.network == .ready && setup.developerMode != false,
              signedIn: certificates.defaultAppleID != nil, answered: answered || automatic)
    }

    private var frame: HorizonGuide.Frame {
        switch stage {
        case .pair: return .pairing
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
            return .init(label: "FIRMA PERSONALE", heading: "Account Apple", detail: "Usa lo stesso account scelto in a-Shell")
        case .updates:
            return .init(label: "HORIZON  /  AGGIORNAMENTI", heading: "Scegli gli aggiornamenti", detail: "Il rinnovo dei profili è indipendente")
        case .ready: return .init(label: "HORIZON  /  CATALOGO", heading: "Apri Aura Music", detail: "Verifica la fonte Horizon HubSoft e conferma Installa")
        }
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                ProgressView(value: Double(stage.rawValue), total: 5)
                HorizonGuidePreview(guide: guide)
                    .aspectRatio(16/9, contentMode: .fit)
                    .accessibilityHidden(true)
                if !guide.warning.isEmpty { Text(guide.warning).font(.footnote).foregroundStyle(.orange) }
                switch stage {
                case .pair: pairingStep
                case .connection: connectionStep
                case .account: accountStep
                case .updates: updatesStep
                case .ready: readyStep
                }
                if !guide.floating {
                    Button("Mostra guida in PiP") { guide.start() }
                }
                if setup.isPaired && !pairing.isActive {
                    DisclosureGroup("Gestisci associazione") {
                        Button("Abbina di nuovo con Atelier") { guide.beginPairing() }
                            .disabled(!PhonePairing.isSupported)
                        Button("Rimuovi associazione", role: .destructive) { confirmRemoval = true }
                            .confirmationDialog("Disattivare l’associazione e i rinnovi su questo iPhone?", isPresented: $confirmRemoval, titleVisibility: .visible) {
                                Button("Rimuovi", role: .destructive) { setup.removeSetup() }
                            }
                    }
                }
                if !pairing.log.isEmpty {
                    DisclosureGroup("Registro di associazione", isExpanded: $showLog) {
                        Text(pairing.log.joined(separator: "\n")).font(.caption.monospaced()).textSelection(.enabled)
                    }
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
        .onChange(of: frame, initial: true) { _, next in
            if !pairing.isActive && phase == .active { guide.display(next) }
        }
        .onChange(of: phase) { _, state in
            if state == .active { if !pairing.isActive { guide.display(frame) }; Task { await setup.refresh() } }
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
            }
        }
    }

    @ViewBuilder private var pairingStep: some View {
        Text("1 · Abbina questo iPhone").font(.title2.bold())
        Text("Engine si presenta a iOS come «Atelier». Il codice viene generato qui dopo il tocco su «Abbina con Atelier». Non serve un computer.")
        if PhonePairing.isSupported {
            Text("Impostazioni → Privacy e sicurezza → Modalità sviluppatore → Abbina con Atelier. Se iOS chiede prima il codice di sblocco, inseriscilo solo nelle Impostazioni.")
            switch pairing.status {
            case .idle, .paired, .failed:
                if case .failed(let reason) = pairing.status {
                    Text(reason).foregroundStyle(.orange)
                    Text("Controlla Wi-Fi e accesso alla rete locale per Engine, poi riprova.")
                    Button("Permessi di Engine") { setup.openOwnSettings() }
                }
                action("Avvia abbinamento e apri Impostazioni") { guide.beginPairing() }
            case .starting: ProgressView("Consenti l’accesso alla rete locale…")
            case .ready, .enterCode:
                if case .enterCode(let code) = pairing.status {
                    Text(code).font(.largeTitle.monospacedDigit().bold()).privacySensitive()
                    Text("Digita questo codice in Impostazioni. Non condividerlo.")
                } else {
                    Text("Se Atelier non compare, esci da Modalità sviluppatore e rientra. Mantieni aperto il riquadro.")
                }
                action("Apri Modalità sviluppatore") { guide.open(.developer) }
            }
            if pairing.isActive { Button("Annulla abbinamento", role: .cancel) { pairing.cancel() } }
        } else {
            Text("L’associazione direttamente su iPhone richiede iOS 27 o successivo.")
        }
    }

    @ViewBuilder private var connectionStep: some View {
        Text("2 · Verifica la connessione").font(.title2.bold())
        if !refreshed || setup.isCheckingAgain { ProgressView("Verifica del servizio iOS…") }
        else if setup.developerMode == false {
            Text("Apri Privacy e sicurezza → Modalità sviluppatore. Attivala, riavvia e conferma. Poi riapri Engine.")
            action("Apri Modalità sviluppatore") { guide.open(.developer) }
        } else {
            Text("Collegati al Wi-Fi. In Clash Mi attiva Loopback e torna qui. Se usi già LocalDevVPN puoi connetterla al posto di Clash Mi.")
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
        Text("3 · Firma con il tuo account Apple").font(.title2.bold())
        Text("Usa l’account della prima installazione. Un eventuale codice di verifica Apple è diverso dal codice di Atelier e non viene mostrato in PiP.")
        if !certificates.appleIDs.isEmpty {
            NavigationLink("Seleziona un account per le installazioni") { CertificatesView() }
        }
        action("Accedi con account Apple") { guide.start(); certificates.beginSignIn() }
    }

    @ViewBuilder private var updatesStep: some View {
        Text("4 · Aggiornamenti").font(.title2.bold())
        Text("Vuoi installare automaticamente le nuove versioni delle app? Per impostazione iniziale servono alimentazione, Wi-Fi e tunnel attivo. iOS decide quando eseguire il lavoro in background.")
        Text("Engine tenta comunque di rinnovare i profili personali prima della scadenza. Verifica la data nel pannello Horizon.")
        action("Attiva aggiornamenti automatici") { AutoUpdates.setEnabled(true); answered = true }
        Button("Non ora") { answered = true }
    }

    @ViewBuilder private var readyStep: some View {
        Text("5 · Pronto per installare").font(.title2.bold())
        Text("Apri Aura Music, verifica la fonte Horizon HubSoft e conferma l’installazione. Controlla la scadenza nella Libreria dopo la firma.")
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
