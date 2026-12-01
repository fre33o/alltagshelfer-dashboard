/// <reference types="@sveltejs/kit" />
/// <reference no-default-lib="true"/>
/// <reference lib="esnext" />
/// <reference lib="webworker" />
// Offline start: app files come from the cache, /api always goes to the network.
import { assets, immutable } from '$app/manifest';
import { version } from '$app/env';

const sw = self as unknown as ServiceWorkerGlobalScope;
const CACHE = `ah-${version}`;
const FILES = [...immutable, ...assets].map(({ path }) => (path.startsWith('/') ? path : `/${path}`));

sw.addEventListener('install', (ev) => {
	ev.waitUntil(caches.open(CACHE).then((c) => c.addAll([...FILES, '/'])).then(() => sw.skipWaiting()));
});

sw.addEventListener('activate', (ev) => {
	ev.waitUntil(
		caches
			.keys()
			.then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
			.then(() => sw.clients.claim())
	);
});

sw.addEventListener('fetch', (ev) => {
	const url = new URL(ev.request.url);
	if (ev.request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return;
	ev.respondWith(
		(async () => {
			const cache = await caches.open(CACHE);
			const hit = await cache.match(FILES.includes(url.pathname) ? url.pathname : ev.request);
			if (hit) return hit;
			try {
				return await fetch(ev.request);
			} catch {
				// single page app: unknown paths fall back to the cached start page
				return (await cache.match('/')) ?? Response.error();
			}
		})()
	);
});
