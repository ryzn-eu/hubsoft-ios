"""Install the guided, account-only iPhone setup after applying the Horizon base patch."""
from pathlib import Path
import shutil
here = Path(__file__).parent
src = Path('Atelier/Sources')
for name in ['HorizonGuide.swift', 'HorizonSetup.swift']:
    shutil.copy(here / name, src / name)

def change(path, old, new):
    p = src / path
    s = p.read_text()
    assert old in s, (p, old)
    p.write_text(s.replace(old, new))

def between(path, start, end, new=''):
    p = src / path
    s = p.read_text()
    i = s.index(start)
    j = s.index(end, i)
    p.write_text(s[:i] + new + s[j:])

p = 'RouteA/PhonePairing.swift'
change(p, 'private(set) var status: Status', '@ObservationIgnored weak var guide: HorizonGuide?\n\tprivate(set) var status: Status')
change(p, 'if status != oldValue { PairingLiveActivity', 'if status != oldValue { guide?.changed(status); PairingLiveActivity')
p = 'RouteA/RouteASetup.swift'
between(p, '/// Opens iOS Settings on its main page', '// MARK: Developer Mode', '''func openDeveloperModeSettings() async {
        _ = await HorizonDestination.developer.open()
    }

    ''')
between(p, '/// Picks a pairing file made elsewhere', '/// Removes the setup:')
p = 'RouteA/InstallSetupView.swift'
between(p, '/// Settings › Installs › Setup', "/// What the setup adds")
between(p, 'static let intro =', 'private static var keepsInstalling:', '''static let intro = "Abbina l’iPhone ad Atelier, attiva il tunnel e accedi con il tuo account Apple."
    static let setUp = "Mantieni attivi Wi-Fi e tunnel per gli aggiornamenti e i rinnovi."
    static let finished = "Configurazione completata. " + setUp
    static let removal = "Rimuovendo l’associazione disattivi installazioni e rinnovi automatici."

    ''')
change(p, 'Finish Setting Up', 'Configura Engine')
change(p, 'Atelier already installs your apps.** A one-time setup also lets it:', 'Abbina questo iPhone.** Con Engine puoi')
change(p, 'It also lets Atelier:', 'Con Engine puoi')
change(p, 'Update your apps in the background', 'Aggiornare le app in background')
change(p, 'Keep installing when you leave it', 'Proseguire l’installazione quando cambi app')
change(p, "Keep apps' data when it signs them again", 'Conservare i dati durante il rinnovo')
p = 'Install/AdvancedInstallsView.swift'
between(p, '@State private var setup', 'private var endpointProblem')
between(p, 'Section {\n\t\t\t\tButton {\n\t\t\t\t\tsetup.pickPairingFile()', 'Section {\n\t\t\t\tToggle("Use custom anisette')
between(p, '// A file the picker saved', '\n\t}\n}')
p = 'Onboarding/Welcome.swift'
file = src / p
s = file.read_text().split('/// The welcome, and Get Ready pushed')[0]
# A previous build may have dismissed the old welcome before getting paired.
s = s.replace('if defaults.bool(forKey: Self.shownKey) {','''if PhonePairing.isSupported && !defaults.bool(forKey: "horizon.guide.v1") &&
            (!RouteASetup.shared.isPaired || CertificatesModel.shared.defaultAppleID == nil) {
            isShowing = true
        } else if defaults.bool(forKey: Self.shownKey) {''')
s = s.replace('UserDefaults.standard.set(true, forKey: Self.shownKey)', 'UserDefaults.standard.set(true, forKey: "horizon.guide.v1")\n        UserDefaults.standard.set(true, forKey: Self.shownKey)')
file.write_text(s + '''struct WelcomeFlow: View {
    @Environment(CertificatesModel.self) private var certificates
    var body: some View {
        NavigationStack { InstallSetupView(welcome: true) }
            .modifier(AppleIDSignInSheet(certificates: certificates))
    }
}
''')
p = 'Certificates/CertificatesView.swift'
between(p, 'Label("No certificates"', '.listRowBackground(Color.clear)', '''Label("Account Apple", systemImage: "person.badge.key")
                } description: {
                    Text("Usa lo stesso account Apple con cui hai installato Engine.")
                } actions: {
                    Button("Accedi con account Apple") { model.beginSignIn() }
                        .buttonStyle(.borderedProminent)
                }
                ''')
between(p, '// One menu for both ways in.', '\n\t\t}\n\t}', '''Button("Accedi con account Apple", systemImage: "plus") { model.beginSignIn() }''')
change(p, '.navigationTitle("Certificates")', '.navigationTitle("Account Apple")')
p = 'Onboarding/CheckupViews.swift'
change(p, 'case .importCertificate: "Import Certificate"', 'case .importCertificate: "Accedi con account Apple"')
change(p, '"Sign In with Apple ID"', '"Accedi con account Apple"')
change(p, 'certificates.beginImport()', 'certificates.beginSignIn()')
p = '../../Packages/AtelierKit/Sources/CertKit/Checkup.swift'
between(p, 'let hint = facts.ownProfile.map', '\n\t\t}\n\t\tlet name = certificate.displayName', '''return Item(
                kind: .certificate, state: .todo, title: "Account Apple",
                text: "Usa l’account con cui hai installato Engine per firmare le app e rinnovare i profili.",
                actions: [.signInWithAppleID], summary: "Accesso richiesto"
            )''')
change(p, 'actions: [.importCertificate]', 'actions: [.signInWithAppleID]')
for p in ['LibraryViews.swift','Tabs.swift','Install/InstallBar.swift']:
    change(p, 'certificates.beginImport()', 'certificates.beginSignIn()')
    change(p, '"Import Certificate"', '"Accedi con account Apple"')
change('Install/InstallBar.swift', 'short ? "Import"', 'short ? "Accedi"')
p = 'Install/InstalledConflictViews.swift'
between(p, 'if question.conflict.canImport {', 'if question.canCopy {')
between(p, 'if conflict.canImport {', 'if model.copyTarget != nil {')
p = 'AppleID/AppleIDInstallViews.swift'
between(p, 'TrustStep(number: 1', '\n\t\t\t\t} footer: {', r'''TrustGuide()
                    TrustStep(number: 1, text: "Impostazioni → Generali → VPN e gestione dispositivo.")
                    TrustStep(number: 2, text: "In App sviluppatore verifica che il profilo corrisponda a \(prompt.appleID).")
                    TrustStep(number: 3, text: "Autorizza solo il tuo account e conferma l’avviso di iOS. Poi apri l’app.")''')
change(p, 'Trust Your Apple ID', 'Autorizza il tuo account')
between(p, 'is installed. iOS opens it', '")', 'è installata. Ora autorizza la firma su questo iPhone.')
between(p, 'iOS asks again once', '")', 'Se il profilo è già autorizzato, puoi aprire l’app.')
for p in ['RouteA/PhonePairing.swift','RouteA/PairingLiveActivity.swift','../Shared/PairingActivityAttributes.swift','../LiveActivity/PairingActivityWidget.swift']:
    file = src / p
    s = file.read_text()
    for a,b in [('Open Settings › Privacy & Security › Developer Mode and tap Pair with Atelier','Privacy e sicurezza → Modalità sviluppatore → Abbina con Atelier'), ('Settings › Privacy & Security › Developer Mode','Privacy e sicurezza → Modalità sviluppatore'),('then tap Pair with Atelier under Other Devices','Poi tocca Abbina con Atelier'),('Enter this code','Inserisci questo codice'), ('Come back to Atelier','Torna in Engine'),('Tap to return to Atelier','Tocca per tornare in Engine'), ('Go to Settings › Developer Mode','Apri Modalità sviluppatore'),('Enter it in Settings','Inseriscilo nelle Impostazioni')]:
        s = s.replace(a,b)
    file.write_text(s)
p = '../LiveActivity/PairingActivityWidget.swift'
change(p, 'Text(state.code ?? "")', 'Text(state.code ?? "").lineLimit(1).minimumScaleFactor(0.65)')
change(p, 'Text(code)\n', 'Text(code).lineLimit(1).minimumScaleFactor(0.65)\n')
change(p, 'Text("Paired")', 'Text("Fatto")')
change(p, 'Getting ready', 'Preparazione')
change(p, 'Getting the pairing service ready…', 'Preparazione in corso…')
change(p, 'Pairing this ', 'Abbina ')
change(p, ' paired"', ' abbinato"')
change(p, 'Text("Step ', 'Text("Passo ')
change(p, ' of \\(total)', ' di \\(total)')
change('RouteA/PairingLiveActivity.swift', 'Pairing code ', 'Codice Atelier ')
p = 'AppleID/AppleIDSignInView.swift'
for old, new in [
    ('"Sign In with Apple ID"', '"Account Apple"'), ('"Sign In"', '"Accedi"'), ('"Sign In Again"', '"Accedi di nuovo"'),
    ('"Cancel"', '"Annulla"'), ('"Done"', '"Fine"'), ('"Continue"', '"Continua"'),
    ('"Use for Installs"', '"Usa per le installazioni"'), ('"Signed In"', '"Accesso riuscito"'),
    ('"A free Apple ID"', '"Account gratuito"'), ('"3 apps at a time"', '"Fino a 3 app insieme"'),
    ('"10 new apps allowed a week."', '"10 nuovi identificativi a settimana."'),
    ('"Profiles last 7 days,"', '"La firma dura 7 giorni."'),
    ('" and Atelier renews them every week, without reinstalling."', '" Engine prova a rinnovarla prima della scadenza."'),
    ('" Each app’s first install takes one; updates don’t."', '" Le estensioni possono richiederne altri."'),
    ('" on this \\(ThisDevice.name). A fourth needs one of them deleted first."', '" su questo iPhone."'),
    ('"Atelier makes a certificate for this \\(ThisDevice.name) with it, then the profiles your apps need."', '"Usa lo stesso account della prima installazione per firmare le app."'),
    ('"Your password only goes to Apple."', '"La password viene inviata solo ad Apple."'),
    (' Atelier keeps Apple’s sign-in token instead, in this \\(ThisDevice.name)’s Keychain and never synced, and renews your apps with it every week.', ' Engine conserva nel portachiavi locale il token di accesso per i rinnovi.'),
    ('A public server vouches for the sign-in.', 'La verifica usa un server pubblico.'),
    (' Apple wants another device’s word for it, which Atelier gets from an anisette server. It never sees your password.', ' Il server anisette fornisce i dati per la verifica e non riceve la password.'),
]:
    change(p, old, new)
