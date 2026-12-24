(() => {
  const flow = document.getElementById('guided-install');
  if (!flow) return;

  const bootstrap = 'https://ryzn-eu.github.io/hubsoft-ios/assets/hubsoft-start.py';
  const sha256 = 'a4a5ab5af349d70ff7f8f2c62650ed4a69d44cd69b05b0c596eebdf6b379fc47';
  const localDirectory = '"$HOME/Documents/.hubsoft"';
  const localScript = '"$HOME/Documents/.hubsoft/bootstrap.py"';
  const pendingScript = '"$HOME/Documents/.hubsoft/bootstrap.next.py"';
  function sideloader(action) {
    const command = [
      `mkdir -p ${localDirectory}`,
      `curl -fsSL --connect-timeout 20 --proto '=https' --proto-redir '=https' -o ${pendingScript} ${bootstrap}`,
      `printf '%s  %s\\n' '${sha256}' ${pendingScript} | shasum -a 256 -c`,
      `mv ${pendingScript} ${localScript}`,
      `python3 ${localScript} ${action}`,
    ].join(' && ');
    return 'ashell:' + encodeURIComponent(command);
  }

  const profile = 'https://raw.githubusercontent.com/iamgasgass/iLoaderX/1236fedb15ee771a4fc2ba7158f3c0cf63f81e10/site/Loopback.yaml';
  const steps = [
    {
      title: 'Installa il componente di connessione',
      help: 'HubSoft apre Clash Mi nell’App Store. Tocca Ottieni e torna qui al termine.',
      label: 'Apri App Store',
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
      title: 'Installa Aura Music',
      help: 'HubSoft apre il sideloader, scarica l’IPA e verifica l’impronta. Tieni aperto a-Shell e conferma l’associazione e la firma quando richieste.',
      label: 'Avvia il sideloader',
      url: sideloader('install'),
    },
  ];
  const title = document.getElementById('install-step-title');
  const help = document.getElementById('install-step-help');
  const action = document.getElementById('install-step-action');
  const back = document.getElementById('install-step-back');
  const next = document.getElementById('install-step-continue');
  const renewal = document.getElementById('renew-aura');
  const storageKey = 'hs.aura.bootstrap.v1';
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
    next.hidden = step === steps.length - 1;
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
    if (step === steps.length - 1) return;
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
  back.addEventListener('click', () => move(step - 1));
  next.addEventListener('click', () => move(step + 1));
  renewal.href = sideloader('renew');
})();
