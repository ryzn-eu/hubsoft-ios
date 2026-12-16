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
