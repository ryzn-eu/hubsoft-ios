(() => {
  const flow = document.getElementById('guided-install');
  if (!flow) return;

  const bootstrap = 'https://ryzn-eu.github.io/hubsoft-ios/assets/hubsoft-engine-start.py?v=9edc158df140';
  const sha256 = '9edc158df140bffed143676326761414e266bb0230516855dac52e945e5c2475';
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
  const $ = id => document.getElementById(id);
  const steps = [
    {
      title:'Scarica Clash Mi', help:'Questa app gratuita collega Engine al tuo iPhone.',
      label:'Apri App Store', guide:'clash', url:'https://apps.apple.com/it/app/id6744321968',
      detail:'È l’app gratuita che collega Engine al tuo iPhone. Se vedi «Apri», l’app è già installata.',
      skip:'Ho già Clash Mi',
    },
    {
      title:'Attiva Loopback', help:'Consenti la VPN di Clash Mi se iOS lo chiede. Poi torna qui.',
      label:'Apri Clash Mi', guide:'vpn', url:'clashmi://install-config?url=' + encodeURIComponent(profile) + '&name=Loopback&overwrite=false',
      detail:'Se manca Loopback, in Clash Mi tocca + e scegli di aggiungere un profilo da link. Copia l’indirizzo qui sotto. Verifica il profilo prima di accettare.',
      returned:['Sei connesso?', 'Continua solo se Clash Mi mostra «Connesso».', 'Sì, continua'],
      skip:'Loopback è già connesso',
    },
    {
      title:'Scarica a-Shell', help:'Questa app gratuita avvia la firma sull’iPhone.',
      label:'Apri App Store', guide:'shell', url:'https://apps.apple.com/it/app/id1473805438',
      detail:'a-Shell esegue il programma di firma siboot X sull’iPhone. Se vedi «Apri», è già installata.',
      skip:'Ho già a-Shell',
    },
    {
      title:'Installa Engine', help:'a-Shell avvierà siboot X. Consenti l’accesso alla rete locale.',
      label:'Avvia in a-Shell', guide:'pair', url:sideloader(),
      detail:'HubSoft avvia siboot X e verifica il download di Engine. In Privacy e sicurezza → Modalità sviluppatore tocca «Abbina con siboot X». Se riavvii, conferma Attiva e torna qui. Se vedi la vecchia versione, chiudi a-Shell e riprova. Per aggiornare scegli «Aggiorna Engine» senza eliminare l’app.',
      skip:'Engine è sulla Home',
    },
    {
      title:'Autorizza il tuo account', help:'In «App sviluppatore» tocca il tuo account e scegli «Autorizza». Conferma solo il tuo profilo.',
      label:'Apri Impostazioni', guide:'trust', url:'settings-navigation://com.apple.Settings.General/ManagedConfigurationList',
      detail:'Se iOS non apre la pagina, vai in Impostazioni → Generali → VPN e gestione dispositivo. Se l’account è già autorizzato puoi continuare.',
      returned:['Account autorizzato?', 'Se hai confermato il tuo profilo, ora puoi aprire Engine.', 'Sì, continua'],
      skip:'Il mio account è già autorizzato',
    },
    {
      title:'Apri Engine', help:'Nelle Impostazioni scegli «Abbina con Atelier». Il nuovo codice apparirà nel riquadro.',
      label:'Apri Engine', guide:'engine', url:'hubsoftengine://dashboard',
      detail:'In Engine apri Configurazione guidata. Se la Dynamic Island mostra un’icona, tienila premuta. Se manca il codice, torna in Engine senza annullare. Per aggiornare dalla vecchia versione riapri a-Shell.',
    },
  ];
  const captions = {
    clash: 'Tocca «Ottieni», poi torna in HubSoft.',
    vpn: 'Tocca «Aggiungi», poi connetti Loopback.',
    shell: 'Tocca «Ottieni», poi torna in HubSoft.',
    pair: 'Tocca «Avvia abbinamento» in a-Shell e lascia aperto il riquadro.',
    trust: 'Tocca il tuo account, poi scegli «Autorizza».',
    engine: 'Tocca «Abbina iPhone» e segui il nuovo codice.',
    update: 'Tocca «Aggiorna Engine». Non eliminare l’app.',
  };
  const action = $('install-step-action'), video = $('install-guide-video');
  const storage = 'hs.engine.bootstrap.v2', launch = storage + '.launch';
  const save = (key, value) => { try { localStorage.setItem(key, String(value)); } catch {} };
  const read = key => { try { return localStorage.getItem(key); } catch { return null; } };
  let step = Number(read(storage)), pending = false, left = false, busy = false;
  if (!Number.isInteger(step) || !steps[step]) step = 0;
  let confirm = read(storage+'.confirm') === String(step) && !!steps[step].returned;
  let resuming = read(launch) === '1';
  let updating = ['#aggiorna', '#aggiorna-firma'].includes(location.hash);
  if (updating) { step = location.hash === '#aggiorna-firma' ? 3 : 1; confirm = false; }
  // A new launch of the page cannot tell a reboot from a Safari reload.
  // In both cases, ask the user to verify Loopback before resuming the installer.
  let reconnecting = resuming && step === 3;
  if (reconnecting) { step = 1; confirm = false; }


  function help(show) {
    $('help').hidden = !show;
    $('help-open').setAttribute('aria-expanded', String(show));
    $('help-open').textContent = show ? 'Chiudi aiuto' : 'Serve aiuto?';
  }
  function notice(message) {
    $('notice').textContent = message;
    $('notice').hidden = !message;
  }
  function render() {
    const s = steps[step];
    const resume = step === 3 && resuming;
    const [title, body, label] = confirm ? s.returned : reconnecting && step === 1 ?
      ['Riconnetti Loopback', 'Se l’iPhone si è riavviato, conferma prima «Attiva». Apri Clash Mi e connetti Loopback, poi torna qui.', 'Riapri Clash Mi'] : updating && step === 3 ?
      ['Aggiorna Engine', 'Connetti Loopback. In a-Shell tocca «Aggiorna Engine». Usa lo stesso account della prima installazione.', 'Apri a-Shell']
      : resume ?
      ['Riprendi l’installazione', 'Dopo il riavvio conferma «Attiva». Se vedi Engine sulla Home, scegli «Engine è installato».', 'Riprendi in a-Shell']
      : [s.title, s.help, s.label];
    $('position').textContent = (step + 1) + ' di ' + steps.length;
    $('progress').value = step + 1;
    $('install-step-title').textContent = title;
    $('install-step-help').textContent = body;
    $('explanation').textContent = s.detail;
    const openShell = confirm && (updating || reconnecting) && step === 1;
    action.textContent = openShell ? 'Loopback connesso · Apri a-Shell' : label;
    action.href = openShell ? steps[3].url : confirm ? '#continua' : reconnecting && step === 1 ? 'clashmi://' : s.url;
    $('developer-help').hidden = step !== 3 && !reconnecting;
    $('install-step-back').hidden = !step;
    $('repeat').hidden = !confirm;
    $('repeat').href = s.url;
    $('repeat').textContent = 'Riapri · ' + s.label;
    $('profile-link').hidden = step !== 1;
    $('skip').hidden = !s.skip || confirm || resume;
    $('skip').textContent = s.skip || '';
    $('resume').hidden = step === 3;
    $('update').hidden = updating;
    $('installed').hidden = step === 5 || resume;
    $('trust').hidden = step === 4;
    $('engine-ready').hidden = !resume;
    const guide = updating && step === 3 ? 'update' : s.guide;
    const path = './assets/guide-' + guide + '.mp4#t=0.01';
    video.setAttribute('aria-label', captions[guide] + ' Mostra la guida in una finestra.');
    if (video.getAttribute('src') !== path) { video.src = path; video.load(); }
    video.hidden = !!confirm && !inPip();
    $('play-guide').hidden = !!confirm;
    help(false);
    notice('');
  }
  function move(next, ask = false) {
    if (!steps[next]) return;
    if (updating && next !== 1 && next !== 3) {
      updating = false;
      if (['#aggiorna', '#aggiorna-firma'].includes(location.hash)) history.replaceState(null, '', location.pathname + location.search);
    }
    if (updating) history.replaceState(null, '', next === 3 ? '#aggiorna-firma' : '#aggiorna');
    step = next;
    pending = left = busy = false;
    confirm = ask && !!steps[step].returned;
    save(storage, step);
    save(storage + '.confirm', confirm ? step : '');
    render();
    window.scrollTo(0,0);
  }
  const inPip = () => video.webkitPresentationMode === 'picture-in-picture' || document.pictureInPictureElement === video;
  async function showGuide() {
    try {
      video.muted = true;
      const playback = video.play();
      playback?.catch(() => {});
      if (inPip()) return;
      if (video.webkitSupportsPresentationMode?.('picture-in-picture')) {
        video.webkitSetPresentationMode('picture-in-picture');
      } else if (document.pictureInPictureEnabled && video.requestPictureInPicture) {
        await video.requestPictureInPicture();
      } else {
        video.controls = true;
        notice('Puoi seguire le istruzioni anche qui.');
      }
    } catch { video.controls = true; notice('Tocca il video per riaprire la guida.'); }
  }
  function returned() {
    if (!left || document.hidden) return;
    left = busy = false;
    if (!pending) return;
    pending = false;
    // Keep the floating guide playing on return until the user moves on.
    if (!inPip()) video.pause();
    if (step === 0 || step === 2) move(step+1);
    else move(step, !!steps[step].returned);
  }
  function depart(event) {
    if (busy) { event.preventDefault(); return; }
    if (confirm && event.currentTarget === action) {
      if ((updating || reconnecting) && step === 1) { reconnecting = false; move(3); }
      else { event.preventDefault(); move(step+1); return; }
    }
    busy = true;
    setTimeout(() => { busy = false; }, 1200);
    pending = true;
    if (step === 3) { resuming = true; save(launch,1); save(storage,step); }
    if (step === 0 || step === 2) save(storage,step+1);
    else if (steps[step].returned) save(storage+'.confirm',step);
    if (step === 4) notice('Se non si apre, vai in Impostazioni → Generali → VPN e gestione dispositivo.');
    if (step === 5) notice('Se non si apre, tocca Engine dalla Home.');
    video.hidden = false;
    // Start from the user's gesture. Leave the actual link navigation to iOS.
    showGuide();
  }
  action.addEventListener('click', depart);
  $('repeat').addEventListener('click', depart);
  document.addEventListener('visibilitychange', () => { if (document.hidden) left = true; else returned(); });
  window.addEventListener('pagehide', () => { left = true; });
  window.addEventListener('pageshow', returned);
  $('install-step-back').onclick = () => move(step-1);
  $('help-open').onclick = () => help($('help').hidden);
  $('play-guide').onclick = showGuide;
  $('skip').onclick = () => { const next = (updating || reconnecting) && step === 1 ? 3 : step+1; reconnecting = false; move(next); };
  $('update').onclick = () => { updating = true; move(1); };
  window.addEventListener('hashchange', () => {
    if (location.hash === '#aggiorna') { updating = true; move(1); }
  });
  $('resume').onclick = () => move(3);
  $('installed').onclick = $('trust').onclick = $('engine-ready').onclick = () => { resuming = reconnecting = false; save(launch, 0); move(4); };
  video.addEventListener('click', () => { if (!video.controls) showGuide(); });
  video.addEventListener('keydown', event => {
    if (!video.controls && (event.key === 'Enter' || event.key === ' ')) {
      event.preventDefault(); showGuide();
    }
  });
  video.addEventListener('error', () => {
    video.hidden = true;
    if (!confirm) notice(captions[updating ? 'update' : steps[step].guide]);
  });
  render();
})();
