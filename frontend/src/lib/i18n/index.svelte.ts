// Language switch DE/EN. The choice is remembered on this device and sent to the backend,
// so chat and briefing answer in the same language.
import { de, type Dict } from './de';
import { en } from './en';

export type Lang = 'de' | 'en';
const DICTS: Record<Lang, Dict> = { de, en };
const KEY = 'ah_lang';

function stored(): Lang | null {
	try {
		const v = localStorage.getItem(KEY);
		return v === 'de' || v === 'en' ? v : null;
	} catch {
		return null;
	}
}

export const i18n = $state<{ lang: Lang }>({ lang: stored() ?? (navigator.language.startsWith('de') ? 'de' : 'en') });

/** Translate a key; {name} placeholders are filled from vars. */
export function t(key: keyof Dict, vars: Record<string, string | number> = {}): string {
	let s = DICTS[i18n.lang][key] ?? key;
	for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
	return s;
}

/** Use the server language only if the person never picked one on this device. */
export function initLang(serverLang: Lang) {
	if (!stored()) i18n.lang = serverLang;
	document.documentElement.lang = i18n.lang;
}

export function setLang(lang: Lang) {
	i18n.lang = lang;
	document.documentElement.lang = lang;
	try {
		localStorage.setItem(KEY, lang);
	} catch {
		/* private mode */
	}
	fetch('/api/me/language', {
		method: 'PUT',
		headers: { 'content-type': 'application/json' },
		body: JSON.stringify({ language: lang })
	}).catch(() => {});
}

export function locale(): string {
	return i18n.lang === 'de' ? 'de-DE' : 'en-GB';
}
