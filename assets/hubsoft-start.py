"""Start the HubSoft installer inside a-Shell using pinned, verified packages."""

import hashlib
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

UPSTREAM = "https://raw.githubusercontent.com/iamgasgass/sibootX/cbba27d6996bd9e877c83a57b274adc85962eb2d"
RUNTIME = (
    UPSTREAM + "/ashell/bin/sibootx.zip",
    470716,
    "639de7df5e3c0e98b9e3c9d96edfeaeff3c06448500d8e5ee359e6d639c748ff",
)
AURA = (
    "https://github.com/ryzn-eu/hubsoft-ios/releases/download/auramusic-8.3.0-85/AuraMusic-8.3.0-85-test.ipa",
    273458391,
    "9fdb89fbcca47f9c0f2183c96dd8148367f6cc40ac983837bad6c44c67d44bc6",
)
AURA_ID = "europee.aura.horizon.ios"
BLOCK = 1024 * 1024
SHORTCUT_COMMAND = """#!/usr/bin/env python3
from pathlib import Path
import runpy
import sys

if sys.argv[1:] not in ([], ["refresh"]):
    sys.exit("Apri HubSoft per gestire Aura Music.")
script = Path.home() / "Documents" / ".hubsoft" / "bootstrap.py"
sys.argv = [str(script), "renew" if sys.argv[1:] else "install"]
runpy.run_path(str(script), run_name="__main__")
"""


def enable_shortcut(folder):
    """Provide the command expected by the published Clash Mi Shortcut."""
    command = folder.parent / "bin" / "sibootx"
    command.parent.mkdir(parents=True, exist_ok=True)
    try:
        with command.open("x", encoding="utf-8") as file:
            file.write(SHORTCUT_COMMAND)
        command.chmod(0o700)
    except FileExistsError:
        # A separate siboot X installation owns this command.
        return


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


def run(action, folder):
    folder.mkdir(parents=True, exist_ok=True)
    runtime = obtain(folder / "sibootx-2.9.1.zip", RUNTIME)
    # Keep HubSoft's installs and renewal state together in a-Shell's sandbox.
    os.environ["SIBOOTX_HOME"] = str(folder / "sideloader")
    os.environ["SIBOOTX_BASE"] = UPSTREAM
    sys.path.insert(0, str(runtime))
    from sibootx import app as upstream, install, main

    aura = next((entry for entry in install.installed() if entry.original_id == AURA_ID), None)
    if action == "renew":
        if aura is None:
            raise ValueError("Apri HubSoft e completa prima l’installazione di Aura Music")
        return main.main(["refresh", aura.bundle_id])
    enable_shortcut(folder)
    if aura is not None:
        print("HubSoft · Aura Music è già registrata nel sideloader", flush=True)

    running = main.Running.load()
    if running is not None and running.answers():
        return main.main([])

    ipa = obtain(folder / "AuraMusic-8.3.0-85.ipa", AURA)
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

    def show_install(url):
        nonlocal prepared
        show_page(url)
        if prepared is not None and aura is None:
            selected, prepared = prepared, None
            selected.start_install()

    # The PWA already displays first-run requirements before the user taps Install.
    main.first_start = lambda: None
    main.show_page = show_install
    upstream.App = HubSoftApp
    try:
        return main.main([])
    finally:
        main.first_start = first_start
        main.show_page = show_page
        upstream.App = app_class


def main():
    if os.environ.get("TERM_PROGRAM") != "a-Shell" or sys.argv[1:] not in (["install"], ["renew"]):
        print("Avvia il sideloader da HubSoft su iPhone.", file=sys.stderr)
        return 2
    previous = {key: os.environ.get(key) for key in ("SIBOOTX_HOME", "SIBOOTX_BASE")}
    try:
        return run(sys.argv[1], Path.home() / "Documents" / ".hubsoft")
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
