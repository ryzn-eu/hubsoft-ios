"""Start the HubSoft installer inside a-Shell using pinned, verified packages."""

import hashlib
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from types import SimpleNamespace
from urllib.request import urlopen

UPSTREAM = "https://raw.githubusercontent.com/iamgasgass/sibootX/cbba27d6996bd9e877c83a57b274adc85962eb2d"
RUNTIME = (
    UPSTREAM + "/ashell/bin/sibootx.zip",
    470716,
    "639de7df5e3c0e98b9e3c9d96edfeaeff3c06448500d8e5ee359e6d639c748ff",
)
ENGINE = (
    "https://github.com/ryzn-eu/hubsoft-ios/releases/download/engine-0.1.0-b10/HubSoftEngine.ipa",
    13801634,
    "b5cc34e079c22642af8f4be9f9e0476e351514cc9b85584e60ddccb6688a6e19",
)
ENGINE_ID = "io.github.ryzn-eu.hubsoft.engine"
BLOCK = 1024 * 1024
PRIVACY_SETTINGS = "settings-navigation://com.apple.Settings.PrivacyAndSecurity"
DEVELOPER_SETTINGS = PRIVACY_SETTINGS + "/DEVELOPER_MODE"
PROFILE_SETTINGS = "settings-navigation://com.apple.Settings.General/ManagedConfigurationList"
PROFILE_FALLBACK = "prefs:root=General&path=ManagedConfigurationList"
DASHBOARD = "hubsoftengine://aura"


def pairing_page(page):
    """Use the existing siboot X video, including its pairing session, for all external steps."""
    def patch(old, new):
        nonlocal page
        if page.count(old) != 1:
            raise ValueError("Versione della guida non compatibile: " + old[:32])
        page = page.replace(old, new, 1)

    patch("</style>", """
:root[data-horizon] { --blue:#1763d4; --navy:#124482; }
:root[data-horizon] .btn.primary { min-height:52px; padding:12px 14px; white-space:normal; }
:root[data-horizon] .btn.secondary { min-height:44px; white-space:normal; }
:root[data-horizon] summary { padding:10px 0; cursor:pointer; }
</style>""")
    patch("bg.addColorStop(0, '#4a0d1a'); bg.addColorStop(1, '#14060a');",
          "bg.addColorStop(0, '#143a61'); bg.addColorStop(1, '#081423');")
    patch("glow.addColorStop(0, 'rgba(255,112,130,.18)'); glow.addColorStop(1, 'rgba(255,112,130,0)');",
          "glow.addColorStop(0, 'rgba(82,179,255,.15)'); glow.addColorStop(1, 'rgba(82,179,255,0)');")
    # The PiP is owned by a-Shell. Only the local pairing PIN may enter its canvas.
    # Never render account data, verification codes, installation logs or incoming URLs.
    a = page.index("  if (pipWanted === 'pair') {")
    b = page.index("  if (pipWanted === 'lc') {", a)
    page = page[:a] + """
  const guide = (title, line) => [L(title, 47), L(line, 34, PIP_SOFT, 600)];
  if (pipWanted === 'trust') return [L('VPN e gestione dispositivo', 34, PIP_SOFT), L('Tocca il tuo account', 50), L('Poi scegli «Autorizza»', 38)];
  if (pipWanted === 'developer') return guide('Modalità sviluppatore', 'Attiva e riavvia. Poi torna in HubSoft.');
  if (pipWanted === 'pair') {
    const code = S?.pairing?.code;
    if (typeof code === 'string' && /^[0-9]{6}$/.test(code))
      return [L('Digita in Impostazioni', 37, PIP_SOFT), L(code.slice(0,3) + ' ' + code.slice(3), 108)];
    if (status.startsWith('Wrong code')) return guide('Riprova', 'Tocca «Abbina con siboot X»');
    if (S?.pairing) return [L('Privacy e sicurezza', 34, PIP_SOFT), L('Modalità sviluppatore', 46), L('Tocca «Abbina con siboot X»', 35)];
    if (S?.question?.kind === 'pairing') return guide('Attendi…', 'Tieni aperto il riquadro');
    if (S?.device?.paired && document.hidden) return guide('iPhone abbinato', 'Torna in a-Shell');
    if (S?.question?.kind === 'code') return guide('Verifica Apple', 'Usa il codice ricevuto da Apple');
    if (S?.question?.kind === 'signin') return guide('Accedi in a-Shell', 'Usa il tuo account Apple');
    if (S?.question?.kind === 'choice') return guide('Controlla la richiesta', 'Leggi le opzioni in a-Shell');
    if (S?.run?.done) return guide('Engine installato', 'Torna in a-Shell per autorizzarlo');
    if (S?.run?.error) return guide('Apri a-Shell', 'Controlla il messaggio');
    if (S?.run?.running) return guide('Attendi in a-Shell', 'Installazione di Engine');
    return guide('Torna in a-Shell', 'Controlla l’abbinamento');
  }
""" + page[b:]
    patch("c.fillText('siboot X', 78, 43)", "c.fillText('Horizon  ·  siboot X', 78, 43)")
    patch("const waiting = pipWanted === 'pair' ? !!S.pairing", """if (pipWanted === 'trust' || pipWanted === 'developer') {
    if (pipWentHidden && !inPip()) stopPip();
    return;
  }
  const waiting = pipWanted === 'pair' ? S.run.running || !!S.pairing""")
    # In a-Shell, playing inline first can launch iOS's full-screen player.
    # Ask for PiP in the original tap, then play, as in the pinned runtime.
    patch("pipVid.srcObject = pipCv.captureStream(8);",
          "try { pipVid.srcObject = pipCv.captureStream(8); } catch { /* use the inline instructions */ }")
    patch("pipDraw(); toPip(); pipVid.play().catch(() => {});",
          """pipDraw();
  if (!pipVid.srcObject) return;
  if (!inPip()) toPip();
  if (pipVid.paused) pipVid.play().catch(() => {});""")
    patch("function pairingPopup() {", """
let hubsoftOpenSettings = false, hubsoftOpening = false;
async function hsOpen(action, kind) {
  if (hubsoftOpening || document.hidden) return;
  hubsoftOpening = true;
  try {
    if (kind) {
      startPip(kind);
      for (let n = 0; n < 20 && !inPip() && !document.hidden; n++)
        await new Promise(resolve => setTimeout(resolve, 70));
      if (document.hidden || pipWanted !== kind) return;
      if (kind === 'pair' && !inPip()) {
        toast('Prima apri il riquadro di siboot X. Senza il riquadro iOS può sospendere a-Shell.', true);
        return;
      }
    }
    const result = await act(action, {}, true);
    if (!result.ok) toast(result.message || 'Apri Impostazioni e segui la guida.', true);
  } finally { hubsoftOpening = false; }
}
function pairingPopup() {
  if (hubsoftOpenSettings && !document.hidden && inPip() && !S.pairing.code) {
    hubsoftOpenSettings = false;
    queueMicrotask(() => hsOpen('hubsoft_pairing_settings'));
  }
  const settings = primary('Apri Modalità sviluppatore', () => {
    hubsoftOpenSettings = false;
    hsOpen('hubsoft_pairing_settings', 'pair');
  }, {icon: 'out'});
""")
    patch("S.pairing, S.run.running, S.run.status, S.task && S.task.status",
          "S.pairing, S.run.running, S.run.status, S.task && S.task.status, inPip(), offerPip()")
    patch("if (q.kind === 'pairing') startPip('pair'); answer(q.id, true);",
          "if (q.kind === 'pairing') { hubsoftOpenSettings = true; startPip('pair'); } answer(q.id, true);")
    patch("actions: [show, secondary('Cancel', () => { stopPip();",
          "actions: [settings, show, secondary('Annulla', () => { hubsoftOpenSettings = false; stopPip();")
    patch("secondary('Show Picture in Picture',", "secondary('Mostra guida',")
    patch("title: code ? 'Enter this code in Settings' : 'Waiting for Settings'",
          "title: code ? 'Digita in Impostazioni' : 'Abbina con siboot X'")
    patch("'It’s in the Picture in Picture too.'", "'Leggi le sei cifre nel riquadro. Non condividerle.'")
    a = page.index("               : [steps(['Open Settings › Privacy")
    b = page.index("    actions: [settings, show", a)
    page = page[:a] + """               : [steps(['Apri Privacy e sicurezza → Modalità sviluppatore.', 'In fondo, tocca «Abbina con siboot X».', 'Usa il codice di sblocco, poi le sei cifre nel riquadro.']),
                   stopped && h('p', {class:'error'}, 'iOS ha sospeso a-Shell. Riapri la guida, poi esci e rientra in Modalità sviluppatore.'),
                   h('details', null, h('summary', null, 'Serve aiuto?'),
                     h('p', {class:'msg'}, 'Se «Abbina con siboot X» gira a vuoto, torna in a-Shell e premi Annulla. Verifica Wi-Fi e il permesso Rete locale per a-Shell. Riconnetti Loopback in Clash Mi, poi riprendi da HubSoft e lascia aperto il riquadro di siboot X.'))],
""" + page[b:]
    patch("const close = () => { ui.runPopup = false; render(); };",
          "const close = () => { ui.runPopup = false; if (['trust','developer','pair'].includes(pipWanted)) stopPip(); render(); };")
    patch("const d = r.done;\n    return popup({art:", """const d = r.done;
    if (d.hubsoft) return popup({art: appArt(r.build), title: 'Engine installato',
      body: [h('p', {class:'msg'}, 'In Generali → VPN e gestione dispositivo, tocca il tuo account in App sviluppatore e scegli Autorizza. Conferma solo se riconosci il profilo.'), notes(d.notes)],
      actions: [primary('Autorizza il mio account', () => hsOpen('hubsoft_trust', 'trust'), {icon:'out'}),
        secondary('Già autorizzato · Apri Aura in Engine', () => { stopPip(); hsOpen('hubsoft_engine'); }),
        secondary('Chiudi', close)]});
    return popup({art:""")
    patch("const guideAction = g && g.action;", """const guideAction = g && g.action;
  if (guideAction && guideAction[1] === 'devmode_show') return popup({
    icon:'link', title:'Attiva Modalità sviluppatore',
    body:[steps(['Apri Privacy e sicurezza → Modalità sviluppatore.', 'Attiva e riavvia. Dopo lo sblocco conferma Attiva.', 'Torna in HubSoft e tocca Riprendi.'])],
    actions:[primary('Apri Modalità sviluppatore', () => hsOpen('hubsoft_developer','developer')),
      secondary('Già attiva · Riprova', () => { close(); act('install'); }), secondary('Chiudi', close)]});""")
    patch("const label = again ? 'Reinstall'", """const updating = custom && S.custom?.bundle_id === 'io.github.ryzn-eu.hubsoft.engine' && S.installed.some(x => x.original_id === S.custom.bundle_id);
  const label = updating ? 'Aggiorna Engine' : again ? 'Reinstall'""")
    patch("if (!old) return;\n  if (JSON.stringify(old.choice)", """if (!old) { if (next.run.done?.hubsoft || next.run.guide?.action?.[1] === 'devmode_show') ui.runPopup = true; return; }
  if (!next.pairing && !next.run.running && !next.question) hubsoftOpenSettings = false;
  if (JSON.stringify(old.choice)""")
    # Keep the original account prompts and decisions, and reduce the installer
    # behind them to the task underway. Full siboot X remains available.
    patch("function render() {\n  applyTheme();", """
let hsAdvanced = false;
function hsInstall() {
  const r = S.run;
  const texts = {network:'Verifico la connessione…', pair:'Abbina l’iPhone',
    connect:'Verifico il collegamento…', signin:'Accedi con il tuo account Apple',
    download:'Preparo Engine…', sign:'Firma in corso…', install:'Installazione in corso…', finish:'Ultimo controllo…'};
  const current = r.steps.find(s => s.state === 'active' || s.state === 'waiting');
  const message = r.running ? (texts[current?.key] || 'Attendi…') :
    r.done ? 'Engine è installato' : r.error ? 'Installazione interrotta' : 'Engine è pronto per la firma';
  return [brand('SibootLogo', 'Horizon Engine', null, 'con siboot X'),
    card(h('h2', null, message),
      r.running && bar(r.progress),
      r.running && secondary('Annulla', () => act('cancel')),
      !r.running && r.error && !cancelled(r.error) && h('p', {class:'error'}, r.error),
      !r.running && (r.done || (r.error && !cancelled(r.error))) ?
       primary('Continua', () => {ui.runPopup = true; render();}) : !r.running && installButton()),
    secondary('Altre opzioni di siboot X', () => {hsAdvanced = true; built = null; render();}, {small:true}),
    h('p', {class:'footer'}, 'siboot X · iamgasgass')];
}
function render() {
  applyTheme();""")
    patch("  const r = ui.route;\n  const entering", """
  const simple = !hsAdvanced && ui.route === 'install' && S.choice.build === 'custom' &&
    S.custom?.bundle_id === 'io.github.ryzn-eu.hubsoft.engine';
  document.documentElement.toggleAttribute('data-horizon',simple);
  document.getElementById('tabbar').style.display = simple ? 'none' : '';
  if (simple) {
    if (built !== 'hubsoft') { built = 'hubsoft'; skeleton(['guide'], 'fade'); }
    const sig = JSON.stringify([S.run, ui.runPopup, busy(), S.installed.length]);
    if (slots.guide._sig !== sig) patch(slots.guide, sig, hsInstall);
    drawSheet();
    return;
  }
  const r = ui.route;
  const entering""")
    patch("primary('Sign in', send), secondary('Cancel', cancel)", "primary('Accedi', send), secondary('Annulla', cancel)")
    patch("primary('Try again', () => { close(); act('install'); }", "primary('Riprova', () => { close(); act('install'); }")
    patch("title: g ? g.title : 'Install stopped'", "title: g ? g.title : 'Installazione interrotta'")
    return page


def enable_pairing_settings(web):
    original_action, original_resources = web.action, web.pkgutil

    def action(app, request, session):
        kind = request.get("action")
        if kind not in ("hubsoft_pairing_settings", "hubsoft_trust", "hubsoft_engine", "hubsoft_developer"):
            return original_action(app, request, session)
        with app.lock:
            run = app.i.get("run") or {}
            installed = (run.get("done") or {}).get("hubsoft") is True
            pairing = app.i.get("pairing") is not None
            developer = ((run.get("guide") or {}).get("action") or [None, None])[-1] == "devmode_show"
        if kind == "hubsoft_pairing_settings" and pairing:
            return {"ok": app.open_app(DEVELOPER_SETTINGS) or app.open_app(PRIVACY_SETTINGS),
                    "message": "Impostazioni → Privacy e sicurezza → Modalità sviluppatore."}
        if kind == "hubsoft_developer" and developer:
            try:
                app.developer_mode(False)
            except Exception:
                return {"ok": False, "message": "Apri Privacy e sicurezza → Modalità sviluppatore."}
            return {"ok": bool(getattr(app, "horizon_settings_opened", False)),
                    "message": "Apri Impostazioni → Privacy e sicurezza → Modalità sviluppatore."}
        if kind == "hubsoft_trust" and installed:
            return {"ok": app.open_app(PROFILE_SETTINGS) or app.open_app(PROFILE_FALLBACK),
                    "message": "Impostazioni → Generali → VPN e gestione dispositivo."}
        if kind == "hubsoft_engine" and installed:
            return {"ok": app.open_app(DASHBOARD), "message": "Apri Engine dalla Home e scegli Aura Music dopo aver autorizzato il profilo."}
        return {"ok": False, "message": "Riapri il passaggio corrente in HubSoft."}

    def get_data(package, name):
        data = original_resources.get_data(package, name)
        if name == "web.html":
            return pairing_page(data.decode("utf-8")).encode("utf-8")
        return data

    web.action = action
    web.pkgutil = SimpleNamespace(get_data=get_data)
    return original_action, original_resources


def verify(path, size, digest):
    if not path.is_file() or path.stat().st_size != size:
        return False
    check = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(BLOCK), b""):
            check.update(chunk)
    return check.hexdigest() == digest


def obtain(path, package):
    url, size, digest = package
    if verify(path, size, digest):
        return path
    print(f"HubSoft · Scarico {path.name} ({size / 1_000_000:.1f} MB)", flush=True)
    check = hashlib.sha256()
    count = 0
    with NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", delete=False) as download:
        temporary = Path(download.name)
        try:
            with urlopen(url, timeout=30) as response:
                for chunk in iter(lambda: response.read(BLOCK), b""):
                    count += len(chunk)
                    if count > size:
                        raise ValueError(f"Dimensione inattesa per {path.name}")
                    check.update(chunk)
                    download.write(chunk)
            if count != size or check.hexdigest() != digest:
                raise ValueError(f"Verifica SHA-256 fallita per {path.name}")
            download.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    return path


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    runtime = obtain(folder / "sibootx-2.9.1.zip", RUNTIME)
    # Keep HubSoft's installs and renewal state together in a-Shell's sandbox.
    os.environ["SIBOOTX_HOME"] = str(folder / "sideloader")
    os.environ["SIBOOTX_BASE"] = UPSTREAM
    sys.path.insert(0, str(runtime))
    from sibootx import app as upstream, install, main, web

    engine = next((entry for entry in install.installed() if entry.original_id == ENGINE_ID), None)
    if engine is not None:
        print("HubSoft · Tocca Aggiorna Engine per installare la nuova versione.", flush=True)

    running = main.Running.load()
    if running is not None and running.answers():
        return main.main([])

    ipa = obtain(folder / "HubSoftEngine.ipa", ENGINE)
    prepared = None
    app_class = upstream.App
    first_start = main.first_start
    show_page = main.show_page

    class HubSoftApp(app_class):
        def __init__(self):
            nonlocal prepared
            super().__init__()
            self.set_custom(str(ipa))
            prepared = self

        def ask(self, kind, title, *args, **kwargs):
            if kind == "pairing":
                title = "Abbina l’iPhone"
                kwargs.update(button="Avvia abbinamento",
                              steps=["Consenti l’accesso alla rete locale.", "Tocca «Abbina con siboot X» nelle Impostazioni."],
                              notes=["Non chiudere il riquadro. Mostrerà il codice."])
            elif kind == "signin":
                title = "Accedi con il tuo account Apple"
                if args:
                    args = ("siboot X usa l’account per firmare Engine. La password viene inviata ad Apple.", *args[1:])
            elif kind == "code":
                title = "Codice di verifica Apple"
            return super().ask(kind, title, *args, **kwargs)

        def install_run(self, choice, custom):
            result = super().install_run(choice, custom)
            if (choice.get("build") == "custom" and custom and custom.get("bundle_id") == ENGINE_ID
                    and custom.get("path") == str(ipa)):
                result["hubsoft"] = True
            return result

        def developer_mode(self, turn_on):
            self.horizon_settings_opened = False
            message = super().developer_mode(turn_on)
            if not turn_on:
                self.horizon_settings_opened = self.open_app(DEVELOPER_SETTINGS) or self.open_app(PRIVACY_SETTINGS)
            return message

    def show_install(url):
        nonlocal prepared
        show_page(url)
        if prepared is not None and engine is None:
            selected, prepared = prepared, None
            selected.start_install()

    # The PWA already displays first-run requirements before the user taps Install.
    main.first_start = lambda: None
    main.show_page = show_install
    upstream.App = HubSoftApp
    original_action, original_resources = enable_pairing_settings(web)
    try:
        return main.main([])
    finally:
        main.first_start = first_start
        main.show_page = show_page
        upstream.App = app_class
        web.action, web.pkgutil = original_action, original_resources


def main():
    if os.environ.get("TERM_PROGRAM") != "a-Shell" or sys.argv[1:] != ["install"]:
        print("Avvia il sideloader da HubSoft su iPhone.", file=sys.stderr)
        return 2
    previous = {key: os.environ.get(key) for key in ("SIBOOTX_HOME", "SIBOOTX_BASE")}
    try:
        return run(Path.home() / "Documents" / ".hubsoft")
    except (OSError, ValueError) as error:
        print(f"HubSoft · {error}. Torna a HubSoft e riprova.", file=sys.stderr)
        return 1
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


if __name__ == "__main__":
    sys.exit(main())
