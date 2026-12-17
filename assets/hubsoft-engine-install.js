(() => {
  const flow = document.getElementById('guided-install');
  if (!flow) return;

  const bootstrap = 'https://ryzn-eu.github.io/hubsoft-ios/assets/hubsoft-engine-start.py?v=d60596336d4b';
  const sha256 = 'd60596336d4b0a0a616d9248aea9685c4a6251c979777b162eeed5e4377684e2';
  function sideloader() {
    // a-Shell's URL handler is a command launcher. Use one Python invocation
    // without relying on shell pipelines, expansion or optional utilities.
    const loader = [
      'import hashlib, sys, urllib.request',
      'try:',
      `    with urllib.request.urlopen("${bootstrap}", timeout=30) as response:`,
      '        data = response.read(32768)',
      `    if hashlib.sha256(data).hexdigest() != "${sha256}":`,
      '        raise ValueError("impronta del programma non valida")',
      'except (OSError, ValueError) as error:',
      '    print("HubSoft: impossibile avviare il sideloader:", error)',
      '    sys.exit(1)',
      'sys.argv = ["hubsoft-engine-start.py", "install"]',
      'exec(compile(data, sys.argv[0], "exec"), {"__name__": "__main__"})',
    ].join('\n');
    const encoded = btoa(loader);
    return 'ashell:' + encodeURIComponent(`python3 -c 'exec(__import__("base64").b64decode("${encoded}"))'`);
  }

  const profile = 'https://raw.githubusercontent.com/iamgasgass/iLoaderX/1236fedb15ee771a4fc2ba7158f3c0cf63f81e10/site/Loopback.yaml';
  const steps = [
    {
      title: 'Installa il componente di connessione',
      help: 'HubSoft apre Clash Mi nell’App Store. Tocca Ottieni e torna qui al termine.',
      label: 'Installa Horizon Engine',
      guide: 'clash',
      url: 'https://apps.apple.com/it/app/id6744321968',
    },
    {
      title: 'Attiva la connessione locale',
      help: 'HubSoft passa il profilo Loopback a Clash Mi. Tocca Aggiungi, attiva la connessione e autorizza iOS. Poi torna qui.',
      label: 'Apri il profilo in Clash Mi',
      guide: 'vpn',
      url: 'clashmi://install-config?url=' + encodeURIComponent(profile) + '&name=Loopback&overwrite=false',
    },
    {
      title: 'Installa il componente di firma',
      help: 'HubSoft apre a-Shell nell’App Store. Tocca Ottieni e torna qui al termine.',
      label: 'Apri App Store',
      guide: 'shell',
      url: 'https://apps.apple.com/it/app/id1473805438',
    },
    {
      title: 'Installa Horizon Engine',
      help: 'HubSoft apre il sideloader, scarica l’IPA e verifica l’impronta. Tocca Start pairing e lascia aperto il riquadro Picture in Picture. Nelle Impostazioni conferma «Abbina con siboot X» quando compare.',
      label: 'Avvia il sideloader',
      guide: 'pair',
      url: sideloader(),
    },
  ];
  const title = document.getElementById('install-step-title');
  const help = document.getElementById('install-step-help');
  const action = document.getElementById('install-step-action');
  const connected = document.getElementById('install-vpn-confirm');
  const profileHelp = document.getElementById('install-profile-help');
  const video = document.getElementById('install-guide-video');
  const restartHelp = document.getElementById('install-restart-help');
  const back = document.getElementById('install-step-back');
  const storageKey = 'hs.engine.bootstrap.v2';
  const resumeKey = storageKey + '.launch';
  const installStep = steps.length - 1;
  let step = 0;
  let resuming = false;
  let waiting = false;
  let backgrounded = false;

  function render() {
    const current = steps[step];
    title.textContent = current.title;
    help.textContent = current.help;
    action.textContent = step === installStep && resuming ? 'Riprendi il sideloader' : current.label;
    action.href = current.url;
    back.hidden = step === 0;
    connected.hidden = step !== 1;
    profileHelp.hidden = step !== 1;
    restartHelp.hidden = step !== installStep;
    const guide = './assets/engine-guide-' + current.guide + '.mp4';
    if (video.getAttribute('src') !== guide) video.src = guide;
    video.hidden = false;
  }

  function showGuide() {
    video.play().catch(() => {});
    try {
      if (video.webkitSupportsPresentationMode?.('picture-in-picture')) {
        video.webkitSetPresentationMode('picture-in-picture');
      } else if (document.pictureInPictureEnabled) {
        video.requestPictureInPicture().catch(() => {});
      }
    } catch {
      // Inline controls remain available if iOS declines Picture in Picture.
    }
  }

  function handOffGuide() {
    // a-Shell owns the pairing PiP once the sideloader opens.
    video.pause();
    try {
      if (video.webkitPresentationMode === 'picture-in-picture') {
        video.webkitSetPresentationMode('inline');
      } else if (document.pictureInPictureElement === video) {
        document.exitPictureInPicture().catch(() => {});
      }
    } catch {}
  }

  function move(index) {
    step = index;
    waiting = false;
    backgrounded = false;
    try { localStorage.setItem(storageKey, String(step)); } catch {}
    render();
  }

  try {
    const stored = Number(localStorage.getItem(storageKey));
    if (Number.isInteger(stored) && stored >= 0 && stored < steps.length) step = stored;
    resuming = localStorage.getItem(resumeKey) === '1';
  } catch {}
  render();
  action.addEventListener('click', () => {
    if (step === installStep) {
      handOffGuide();
      resuming = true;
      try {
        localStorage.setItem(storageKey, String(step));
        localStorage.setItem(resumeKey, '1');
      } catch {}
      action.textContent = 'Riprendi il sideloader';
      return;
    }
    showGuide();
    if (step === 1) return;
    waiting = true;
    // Save the next instruction before iOS leaves the page. A return from
    // another app is not a signal that App Store or VPN setup succeeded.
    try { localStorage.setItem(storageKey, String(step + 1)); } catch {}
  });
  document.addEventListener('visibilitychange', () => {
    if (!waiting) return;
    if (document.hidden) backgrounded = true;
    else if (backgrounded) move(step + 1);
  });
  connected.addEventListener('click', event => { event.preventDefault(); move(2); });
  back.addEventListener('click', event => { event.preventDefault(); move(step - 1); });
})();
