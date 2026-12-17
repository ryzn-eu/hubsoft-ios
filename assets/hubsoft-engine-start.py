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
    "https://github.com/ryzn-eu/hubsoft-ios/releases/download/engine-0.1.0-b3/HubSoftEngine.ipa",
    13857971,
    "9336a1df49d6d55527e0edc0b66babba762f9099f903312aa83f18964f8f5b33",
)
ENGINE_ID = "io.github.ryzn-eu.hubsoft.engine"
BLOCK = 1024 * 1024
PRIVACY_SETTINGS = "App-prefs:root=Privacy"


def pairing_page(page):
    script = """
let hubsoftOpenSettings = false;
async function openHubSoftSettings() {
  hubsoftOpenSettings = false;
  const result = await act('hubsoft_pairing_settings', {}, true);
  if (!result.ok) {
    toast(result.message || 'Apri Impostazioni › Privacy e sicurezza › Modalità sviluppatore.', true);
  }
}
"""
    page = page.replace("function pairingPopup() {", script + """
function pairingPopup() {
  if (hubsoftOpenSettings && !document.hidden && inPip()) {
    hubsoftOpenSettings = false;
    queueMicrotask(openHubSoftSettings);
  }
  const settings = !S.pairing.code && inPip() &&
    secondary('Apri Impostazioni', openHubSoftSettings, {icon: 'out'});
""")
    page = page.replace(
        "S.pairing, S.run.running, S.run.status, S.task && S.task.status",
        "S.pairing, S.run.running, S.run.status, S.task && S.task.status, inPip(), offerPip()",
    )
    page = page.replace(
        "if (q.kind === 'pairing') startPip('pair'); answer(q.id, true);",
        "if (q.kind === 'pairing') { hubsoftOpenSettings = true; startPip('pair'); } answer(q.id, true);",
    )
    page = page.replace(
        "actions: [show, secondary('Cancel', () => { stopPip();",
        "actions: [settings, show, secondary('Cancel', () => { hubsoftOpenSettings = false; stopPip();",
    )
    page = page.replace(
        "'Open Settings › Privacy & Security › Developer Mode.', 'Tap Pair with siboot X at the bottom.',",
        "'Apri Impostazioni › Privacy e sicurezza › Modalità sviluppatore.', "
        "'Scorri in fondo e tocca «Abbina con siboot X». Tieni aperto il riquadro Picture in Picture.',",
    )
    page = page.replace(
        "'No Pair with siboot X? Go back from Developer Mode and open it again.'",
        "'Se «Abbina con siboot X» manca, lascia aperto il riquadro, esci da Modalità sviluppatore e rientra.'",
    )
    page = page.replace(
        "'Still nothing: restart the iPhone, then pair again.'",
        "'Se attivi Modalità sviluppatore, l’iPhone si riavvia. Dopo lo sblocco conferma «Attiva», "
        "riapri HubSoft e tocca «Riprendi il sideloader».'",
    )
    return page


def enable_pairing_settings(web):
    original_action, original_resources = web.action, web.pkgutil

    def action(app, request, session):
        if request.get("action") != "hubsoft_pairing_settings":
            return original_action(app, request, session)
        with app.lock:
            pairing = app.i.get("pairing")
            waiting = pairing is not None and not pairing.get("code")
        if not waiting:
            return {"ok": False, "message": "Avvia prima l’associazione in a-Shell."}
        return {"ok": app.open_app(PRIVACY_SETTINGS) or app.open_app("App-prefs:")}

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
        print("HubSoft · Horizon Engine è già registrato. Aprilo dalla Home.", flush=True)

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

        def developer_mode(self, turn_on):
            message = super().developer_mode(turn_on)
            if not turn_on:
                self.open_app(PRIVACY_SETTINGS)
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
