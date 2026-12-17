(() => {
  const root = document.getElementById('store-content');
  const search = document.getElementById('store-search');
  const isPhone = /iPhone|iPod/i.test(navigator.userAgent);
  const cms = 'https://auramusic-hrz-default-rtdb.europe-west1.firebasedatabase.app/horizonStore/v1/catalog';
  const cmsIcons = new Map();
  const base = new URL('./', location.href);
  if (location.hash === '#aggiorna') { location.replace(new URL('setup.html#aggiorna',base)); return; }
  const storage = 'horizon.store.seen.v1';
  const alerts = 'horizon.store.updates.v1';
  let category = '', entries = [], issues = [], refreshing = false, notificationHint = '';
  const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
  function https(value) {
    try { const url = new URL(value); return url.protocol === 'https:' && !url.username && !url.password ? url.href : ''; }
    catch { return ''; }
  }
  function picture(value) {
    if (typeof value === 'string' && /^data:image\/(?:png|jpeg|webp|gif|avif);base64,[A-Za-z0-9+/]+={0,2}$/i.test(value)) return value;
    return https(value);
  }
  function saved(key) {
    try { return JSON.parse(localStorage.getItem(key)) || {}; } catch { return {}; }
  }
  function write(key, value) {
    try { localStorage.setItem(key,JSON.stringify(value)); } catch {}
  }
  function readInterruptedSetup() {
    try { return localStorage.getItem('hs.engine.bootstrap.v2.launch') === '1'; } catch { return false; }
  }
  function intro(title, text) {
    return `<div class="pageintro"><div><span class="eyebrow">HORIZON STORE</span><h1>${esc(title)}</h1><p>${esc(text)}</p></div></div>`;
  }
  function icon(app, priority = false) {
    const letter = `<span aria-hidden="true">${esc(app.name.slice(0,1))}</span>`;
    return `<div class="icon" data-app-icon="${esc(app.id)}">${app.icon ? `<img src="${esc(app.icon)}" alt="" ${priority ? 'fetchpriority="high"' : 'loading="lazy" decoding="async"'}>` : ''}${letter}</div>`;
  }
  function appAction(app) {
    if (app.id === 'engine') return '<a class="btn primary" href="./setup.html#aggiorna">Installa o aggiorna Engine</a>';
    if (app.id === 'aura') return '<a class="btn primary" href="hubsoftengine://aura">Apri in Engine</a><a class="btn secondary" href="./setup.html">Configura Engine</a>';
    return `<a class="btn primary" href="${esc(app.url)}" rel="noopener">Apri app</a>`;
  }
  function tile(app) {
    return `<article class="tile">${icon(app)}<div><a href="#app/${esc(app.id)}"><strong>${esc(app.name)}</strong></a><p>${esc(app.category)}${app.version ? ' · ' + esc(app.version) : ''}</p></div></article>`;
  }
  function render() {
    if (!isPhone) {
      root.innerHTML = intro('Horizon Store', 'Apri questo catalogo su iPhone.') + '<a href="https://hubsoft-horizon.it/" class="btn primary">Vai allo Store Horizon</a>';
      return;
    }
    const route = location.hash.slice(1) || 'home';
    const app = entries.find(item => route === 'app/' + item.id);
    const query = search.value.trim().toLocaleLowerCase('it');
    if (app) {
      root.innerHTML = intro(app.name, app.version) + `<article class="hero">${icon(app,true)}<div><p>${esc(app.description)}</p><div class="actionrow">${appAction(app)}</div>${app.ipa ? `<p><a href="${esc(app.ipa)}">Scarica IPA di prova</a></p>` : ''}</div></article>`
        + (app.images || []).map(src => `<img class="detail-img" src="${esc(src)}" alt="Screenshot di ${esc(app.name)}" loading="lazy">`).join('');
      return;
    }
    const resume = readInterruptedSetup() ? '<p><a class="btn primary" href="./setup.html">Riprendi configurazione dopo il riavvio</a></p>' : '';
    const status = issues.length ? `<p role="status">${esc(issues.join(' '))} <button type="button" class="secondary" data-reload>Riprova</button></p>` : '';
    if (route === 'aggiornamenti') {
      const known = saved(alerts);
      const updates = entries.filter(item => Object.hasOwn(known,item.id));
      root.innerHTML = intro('Aggiornamenti', 'Per aggiornare le app native apri Horizon Engine.') + status
        + '<div class="actionrow"><a class="btn primary" href="hubsoftengine://updates">Apri gli aggiornamenti in Engine</a><a class="btn secondary" href="./setup.html#aggiorna">Aggiorna Engine</a></div>'
        + (updates.length ? `<h2>Nuove versioni rilevate</h2><section class="appgrid">${updates.map(tile).join('')}</section>` : '<p>Nessun nuovo aggiornamento rilevato da questo iPhone.</p>')
        + '<p>Lo Store verifica nuove versioni mentre è aperto. Engine può avvisarti degli aggiornamenti delle app native quando iOS consente un controllo in background.</p>'
        + ('Notification' in window ? '<button type="button" class="secondary" data-notify>Attiva avvisi dello Store</button>' : '')
        + (notificationHint ? `<p role="status">${esc(notificationHint)}</p>` : '');
      return;
    }
    const allCategories = [...new Set(entries.map(item => item.category))];
    const visible = entries.filter(item => (!category || item.category === category) && (!query || [item.name,item.category,item.description].some(v => v.toLocaleLowerCase('it').includes(query))));
    const featured = entries.find(item => item.id === 'aura') || entries[0];
    const hero = route === 'home' && !query && featured
      ? `<article class="hero">${icon(featured,true)}<div><span class="eyebrow">In primo piano</span><h2>${esc(featured.name)}</h2><p>${esc(featured.description)}</p><div class="actionrow"><a class="btn primary" href="#app/${esc(featured.id)}">Vedi app</a><a class="btn secondary" href="./setup.html">Configura Engine</a></div></div></article>` : '';
    root.innerHTML = intro(query ? 'Risultati' : 'Esplora', 'Le applicazioni Horizon per iPhone.') + resume + hero + status
      + '<div class="filters">' + [''].concat(allCategories).map(name => `<button type="button" class="secondary" data-category="${esc(name)}" aria-pressed="${name === category}">${esc(name || 'Tutte')}</button>`).join('') + '</div>'
      + (visible.length ? `<section class="appgrid">${visible.map(tile).join('')}</section>` : '<p>Nessuna applicazione da mostrare.</p>');
  }
  async function get(url) {
    const response = await fetch(url, {cache:'no-store',signal:AbortSignal.timeout(9000)});
    if (!response.ok) throw Error('HTTP ' + response.status);
    return response.json();
  }
  const installKinds = {'europee.aura.horizon.ios':'aura','io.github.ryzn-eu.hubsoft.engine':'engine'};
  async function cmsApps() {
    // Read the small iOS branches first. The whole CMS node also contains images for other platforms.
    const tree = await get(cms + '.json?shallow=true');
    const ids = Object.keys(tree || {}).filter(id => /^[a-z0-9][a-z0-9-]{0,79}$/.test(id) && !Object.values(installKinds).includes(id));
    const results = await Promise.allSettled(ids.map(async id => {
      const field = key => get(cms + '/' + id + '/' + key + '.json');
      const release = await field('distributions/iOS');
      if (release?.mode !== 'web' || !https(release.url)) return null;
      const [name,deleted,published,category,description,version] = await Promise.all(
        ['name','deleted','published','category','description','version'].map(field));
      if (!name || deleted === true || published === false) return null;
      return {id,name:String(name),icon:'',version:String(release.version || version || ''),category:String(category || 'App web'),description:String(description || ''),url:https(release.url),images:(Array.isArray(release.screens) ? release.screens : []).map(picture).filter(Boolean)};
    }));
    return {apps:results.flatMap(result => result.value ? [result.value] : []),
      incomplete:results.some(result => result.status === 'rejected')};
  }
  async function refresh() {
    if (!isPhone || refreshing) return;
    refreshing = true;
    const [remote,packaged] = await Promise.allSettled([cmsApps(),get(new URL('source.json',base))]);
    issues = [];
    if (remote.status === 'rejected') issues.push('Le app del CMS sono momentaneamente indisponibili.');
    if (packaged.status === 'rejected') issues.push('Le release native sono momentaneamente indisponibili.');
    if (remote.value?.incomplete) issues.push('Alcune app del CMS non sono disponibili.');
    entries = remote.value?.apps || [];
    for (const app of entries) {
      const key = app.id + ':' + app.version;
      app.icon = cmsIcons.get(key) || '';
      if (!cmsIcons.has(key)) get(cms + '/' + app.id + '/icon.json').then(picture).then(src => {
        cmsIcons.set(key, src);
        const current = entries.find(item => item.id === app.id && item.version === app.version);
        if (current && src) {
          current.icon = src;
          for (const placeholder of root.querySelectorAll(`[data-app-icon="${app.id}"]`)) {
            placeholder.outerHTML = icon(current, !!placeholder.closest('.hero'));
          }
        }
      }).catch(() => {});
    }
    for (const app of packaged.value?.apps || []) {
      const id = installKinds[app.bundleIdentifier], release = app.versions?.[0];
      if (!id || !release) continue;
      entries.unshift({id,name:app.name,icon:picture(app.iconURL),version:release.version + ' · Build ' + release.buildVersion,category:'App native',description:app.localizedDescription || '',ipa:https(release.downloadURL)});
    }
    const seen = saved(storage), next = {...seen}, changes = saved(alerts);
    const changed = [];
    for (const app of entries) {
      if (app.version && Object.hasOwn(seen,app.id) && seen[app.id] !== app.version) {
        changes[app.id] = app.version;
        changed.push(app);
      }
      next[app.id]=app.version;
    }
    write(storage,next); write(alerts,changes);
    refreshing = false;
    render();
    if (changed.length && 'Notification' in window && Notification.permission === 'granted' && 'serviceWorker' in navigator) {
      const registration = await navigator.serviceWorker.getRegistration();
      registration?.showNotification('Aggiornamenti Horizon', {
        body: changed.map(app => app.name + ' ' + app.version).join(', '),
        tag: 'horizon-store-updates', data: {url: new URL('#aggiornamenti',base).href},
      }).catch(() => {});
    }
  }
  root.addEventListener('load', event => {
    if (event.target instanceof HTMLImageElement && event.target.parentElement.classList.contains('icon')) {
      event.target.nextElementSibling.hidden = true;
    }
  }, true);
  root.addEventListener('error', event => {
    if (event.target instanceof HTMLImageElement && event.target.parentElement.classList.contains('icon')) {
      event.target.hidden = true;
      event.target.nextElementSibling.hidden = false;
    }
  }, true);
  root.addEventListener('click', async event => {
    const target = event.target.closest('button');
    if (!target) return;
    if (target.hasAttribute('data-category')) { category = target.dataset.category; render(); }
    if (target.hasAttribute('data-reload')) refresh();
    if (target.hasAttribute('data-notify')) {
      try {
        notificationHint = await Notification.requestPermission() === 'granted'
          ? 'Avvisi attivi per i controlli dello Store.'
          : 'Aggiungi Horizon alla Home di iPhone per attivare gli avvisi web.';
      } catch { notificationHint = 'Aggiungi Horizon alla Home di iPhone per attivare gli avvisi web.'; }
      render();
    }
  });
  search.addEventListener('input', () => { if (!['#home','#catalogo',''].includes(location.hash)) location.hash = 'catalogo'; render(); });
  addEventListener('hashchange', () => { category=''; render(); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('./sw.js').catch(() => {});
  if (isPhone) { refresh(); setInterval(() => { if (!document.hidden) refresh(); }, 60000); } else render();
})();
