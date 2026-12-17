(() => {
  const flow = document.getElementById('guided-install');
  if (!flow) return;

  const bootstrap = 'https://ryzn-eu.github.io/hubsoft-ios/assets/hubsoft-engine-start.py?v=67ded95c4bfe';
  const sha256 = '67ded95c4bfe529b4c968a7db8ccffeefeeb61b8bb5ef22d4934769822f4afd7';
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
      url: 'https://apps.apple.com/it/app/id6744321968',
    },
    {
      title: 'Attiva la connessione locale',
      help: 'HubSoft passa il profilo Loopback a Clash Mi. Tocca Aggiungi, attiva la connessione e autorizza iOS. Poi torna qui.',
      label: 'Apri il profilo in Clash Mi',
      url: 'clashmi://install-config?url=' + encodeURIComponent(profile) + '&name=Loopback&overwrite=false',
    },
    {
      title: 'Installa il componente di firma',
      help: 'HubSoft apre a-Shell nell’App Store. Tocca Ottieni e torna qui al termine.',
      label: 'Apri App Store',
      url: 'https://apps.apple.com/it/app/id1473805438',
    },
    {
      title: 'Installa Horizon Engine',
      help: 'HubSoft apre il sideloader, scarica l’IPA e verifica l’impronta. Tocca Start pairing e lascia aperto il riquadro Picture in Picture. Nelle Impostazioni conferma «Abbina con siboot X» quando compare.',
      label: 'Avvia il sideloader',
      url: sideloader(),
    },
  ];
  const title = document.getElementById('install-step-title');
  const help = document.getElementById('install-step-help');
  const action = document.getElementById('install-step-action');
  const connected = document.getElementById('install-vpn-confirm');
  const profileHelp = document.getElementById('install-profile-help');
  const back = document.getElementById('install-step-back');
  const storageKey = 'hs.engine.bootstrap.v2';
  let step = 0;
  let waiting = false;
  let backgrounded = false;

  function render() {
    const current = steps[step];
    title.textContent = current.title;
    help.textContent = current.help;
    action.textContent = current.label;
    action.href = current.url;
    back.hidden = step === 0;
    connected.hidden = step !== 1;
    profileHelp.hidden = step !== 1;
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
  } catch {}
  render();
  action.addEventListener('click', () => {
    if (step === 1 || step === steps.length - 1) return;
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
