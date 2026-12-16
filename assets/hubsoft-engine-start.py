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
ENGINE = (
    "https://github.com/ryzn-eu/hubsoft-ios/releases/download/engine-0.1.0-b3/HubSoftEngine.ipa",
    13857971,
    "9336a1df49d6d55527e0edc0b66babba762f9099f903312aa83f18964f8f5b33",
)
ENGINE_ID = "io.github.ryzn-eu.hubsoft.engine"
BLOCK = 1024 * 1024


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
    from sibootx import app as upstream, install, main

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
    try:
        return main.main([])
    finally:
        main.first_start = first_start
        main.show_page = show_page
        upstream.App = app_class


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
