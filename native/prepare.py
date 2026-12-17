"""Apply the HubSoft changes to Atelier b619f83. Run from the upstream tree."""
from pathlib import Path
import shutil
here = Path(__file__).resolve().parent
def edit(path, old, new):
    file = Path(path)
    text = file.read_text()
    assert old in text, (path, old)
    file.write_text(text.replace(old,new))
edit('project.yml','PRODUCT_BUNDLE_IDENTIFIER: com.atelier.app','PRODUCT_BUNDLE_IDENTIFIER: io.github.ryzn-eu.hubsoft.engine')
edit('project.yml','CFBundleDisplayName: Atelier','CFBundleDisplayName: HubSoft Engine')
edit('project.yml','[atelier, altstore, altstore-classic, altstore-pal, sidestore, feather]','[hubsoftengine]')
src='Atelier/Sources/'
p=src+'Install/SelfUpdate.swift'
edit(p,'"com.atelier.app"','"io.github.ryzn-eu.hubsoft.engine"')
edit(p,'https://raw.githubusercontent.com/atelierstore/Atelier/source/source.json','https://ryzn-eu.github.io/hubsoft-ios/source.json')
edit(p,'sourceName = "Atelier"','sourceName = "Horizon HubSoft"')
edit(src+'Onboarding/Welcome.swift','Welcome to Atelier','HubSoft Engine')
edit(src+'Onboarding/Welcome.swift','Install the apps you choose on your \\(ThisDevice.name), signed with your own certificate.','Horizon • Basato su Atelier. Usa la tua firma personale per installare le app.')
p=src+'RootView.swift'
edit(p,'case browse, library, settings','case horizon, browse, library, settings')
edit(p,'var tab = Page.browse','var tab = Page.horizon')
edit(p,'TabView(selection: $tab) {','''TabView(selection: $tab) {
            HorizonView(items: items, tab: $tab)
                .installBar(front: tab == .horizon)
                .tabItem { Label("Horizon", systemImage: "house.fill") }
                .tag(Page.horizon)''')
edit(p,'StoreLinks.shared.open(url)','''if url.scheme?.lowercased() == "hubsoftengine" {
                switch HorizonRoute.parse(url) {
                case .dashboard: tab = .horizon
                case .updates: tab = .library
                case .aura:
                    StoreLinks.shared.open(URL(string: "atelier://viewapp?bundleid=europee.aura.horizon.ios&source=https%3A%2F%2Fryzn-eu.github.io%2Fhubsoft-ios%2Fsource.json")!)
                case nil: break
                }
            } else {
                StoreLinks.shared.open(url)
            }''')
shutil.copy(here/'HorizonView.swift',src)
for directory,filename in [('Sources/SourceKit','HorizonRoute.swift'),('Tests/SourceKitTests','HorizonRouteTests.swift')]:
    shutil.copy(here/filename, Path('Packages/AtelierKit')/directory)
# Recognize an already-connected compatible local tunnel. The original
# service readiness checks and pairing records are still required.
p=src+'RouteA/RouteASetup.swift'
edit(p,'vpnURL.map { UIApplication.shared.canOpenURL($0) } ?? false','''(vpnURL.map { UIApplication.shared.canOpenURL($0) } ?? false)
            || RouteANetwork.interfaces().contains { $0.name.hasPrefix("utun") && $0.address == RouteANetwork.tunnelAddress }''')
p=src+'RouteA/InstallSetupView.swift'
edit(p,'cardText("Get LocalDevVPN from the App Store", "then come back here and tap Connect")','cardText("Connessione locale", "Attiva il tunnel compatibile e torna qui.")')
edit(p,'cardTop("Connect LocalDevVPN"', 'cardTop("Connessione locale"')
edit(p,'Text("LocalDevVPN is a free App Store app. It lets Atelier reach iOS\'s install service on this \\(ThisDevice.name), without sending anything off it.")','Text("Se LocalDevVPN non è disponibile, consulta i requisiti per un tunnel locale compatibile. Attivalo manualmente prima di proseguire.")')
edit(p,'Button("Get LocalDevVPN") { openURL(RouteASetup.localDevVPNAppStore) }','Button("Guida HubSoft") { openURL(URL(string: "https://ryzn-eu.github.io/hubsoft-ios/ios-setup.html#tunnel")!) }')
edit(p,'LocalDevVPN is connected. It switches back to Atelier by itself when an install needs it.', 'Connessione locale attiva. Mantieni il tunnel connesso per i rinnovi.')
edit(p,'LocalDevVPN connected','Tunnel locale attivo')
edit('project.yml', 'Atelier pairs with this', 'HubSoft Engine pairs with this')
edit('project.yml', 'Atelier uses the camera', 'HubSoft Engine uses the camera')
# Keep the tab tree separate from the lifecycle modifiers for Swift type checking.
root = Path(p).parent.parent / 'RootView.swift'
text = root.read_text()
a=text.index('\t\tTabView(selection: $tab)')
b=text.index('\n\t\t.environment(certificates)',a)
tabs=text[a:b]
text=text[:a]+'\t\thorizonTabs(items: items, libraryCount: libraryCount)'+text[b:]
root.write_text(text.replace('\tvar body: some View {','\tprivate func horizonTabs(items: [LibraryItem], libraryCount: Int) -> some View {\n'+tabs+'\n\t}\n\n\tvar body: some View {',1))
# Split the large modifier chain into small independent SwiftUI expressions.
text=root.read_text()
a=text.index('\tvar body: some View {')
b=text.index('\n\t}\n',a)
parts=[text.index('\t\t'+t,a,b) for t in ['horizonTabs(items: items', '.onChange(of: downloads.downloads)', '.onChange(of: installer.isRunning)', '.task(id: Shown(', '.onOpenURL { url in', '.sheet(isPresented: Binding(', '.modifier(WelcomeCover(']]+[b]
out=''
for k,(start,end) in enumerate(zip(parts,parts[1:])):
    prev='\t\thorizonLayer'+str(k-1)+'(items)\n' if k else '\t\tlet libraryCount = items.filter { $0.needsResign || $0.update != nil }.count\n'
    decl='\t\tlet updates = items.filter { $0.update != nil }\n' if k==3 else ''
    out+=f'\tprivate func horizonLayer{k}(_ items: [LibraryItem]) -> some View {{\n'+decl+prev.replace('\t\t','\t\treturn ',1) if k else '\tprivate func horizonLayer0(_ items: [LibraryItem]) -> some View {\n'+prev+'\t\treturn '
    out+=text[start:end]+'\n\t}\n\n'
root.write_text(text[:a]+out+'\tvar body: some View { horizonLayer6(items) }'+text[b+4:])

import runpy
runpy.run_path(str(here / 'guided.py'))
