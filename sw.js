// Static shell only; never cache authentication, Firebase DB, arbitrary IPA, or account data.
const CACHE='hubsoft-horizon-shell-2026-12-17-engine-10-reconnect';
const BASE=new URL('./',self.registration.scope);
const SHELL=['./','./index.html','./setup.html','./assets/store.css','./assets/store.js','./manifest.webmanifest','./ios-setup.html','./assets/hubsoft-engine-install.js?v=9edc158df140','./assets/horizon-logo.png','./assets/horizon-180.png','./assets/horizon-192.png','./assets/horizon-512.png'];
const resources=new Set(SHELL.map(p=>new URL(p,BASE).href));
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL.map(p=>new Request(new URL(p,BASE),{cache:"reload"})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil((async()=>{for(const key of await caches.keys())if(key.startsWith('hubsoft-horizon-shell-')&&key!==CACHE)await caches.delete(key);await self.clients.claim();})()));
self.addEventListener('fetch',event=>{
 const req=event.request,u=new URL(req.url);
 u.hash='';
 if(req.method!=='GET'||u.origin!==BASE.origin||!u.href.startsWith(BASE.href)||(u.search&&!resources.has(u.href)))return;
 const isRoot=u.href===BASE.href||u.href===new URL('./index.html',BASE).href;
 const setup=new URL('./setup.html',BASE).href;
 const guide=new URL('./ios-setup.html',BASE).href;
 const key=isRoot?new URL('./index.html',BASE).href:u.href;
 if(req.mode==='navigate'&&(isRoot||u.href===setup||u.href===guide)){event.respondWith((async()=>{try{const res=await fetch(req);if(!res.ok)throw Error('Network unavailable');try{await (await caches.open(CACHE)).put(key,res.clone());}catch{}return res;}catch{const saved=await (await caches.open(CACHE)).match(key);return saved||new Response('HubSoft richiede una connessione iniziale.',{status:503});}})());return;}
 if(resources.has(u.href)&&!isRoot){event.respondWith((async()=>{const cache=await caches.open(CACHE);const cached=await cache.match(req);return cached||fetch(req);})());}
});
self.addEventListener('notificationclick',event=>{
 if(event.notification.tag!=='horizon-store-updates')return;
 event.notification.close();
 event.waitUntil(self.clients.openWindow(new URL('./#aggiornamenti',BASE).href));
});
