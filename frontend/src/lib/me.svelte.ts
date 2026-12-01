// The logged-in person (from /api/me), shared by all pages.
import { api, type Me } from './api';
import { initLang } from './i18n/index.svelte';

export const session = $state<{ me: Me | null; loaded: boolean }>({ me: null, loaded: false });

export async function loadMe(): Promise<Me | null> {
	try {
		const me = await api.get<Me>('/me');
		session.me = me;
		initLang(me.language);
		document.documentElement.style.setProperty('--accent', me.color);
	} catch {
		session.me = null;
	}
	session.loaded = true;
	return session.me;
}

export function has(module: string): boolean {
	return !!session.me?.modules.includes(module);
}
