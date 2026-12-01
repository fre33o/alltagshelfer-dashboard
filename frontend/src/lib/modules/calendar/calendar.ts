import { api } from '#lib/api';

export type CalDef = { id: string; name: string; color: string };
export type Repeat = { freq: 'daily' | 'weekly' | 'monthly' | 'yearly' | 'custom'; interval: number; until: string | null };
export type CalEvent = {
	id: string;
	calendar: string;
	title: string;
	start: string; // ISO date (all day) or ISO date-time with offset
	end: string;
	all_day: boolean;
	kind: 'event' | 'reminder';
	location: string | null;
	description: string | null;
	repeat: Repeat | null;
};

let cals: Promise<{ calendars: CalDef[]; default: string }> | null = null;
export function calendars() {
	cals ??= api.get('/calendar/calendars');
	return cals;
}

/** YYYY-MM-DD in local time */
export function ymd(d: Date): string {
	const p = (n: number) => String(n).padStart(2, '0');
	return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function addDays(d: Date, n: number): Date {
	const x = new Date(d);
	x.setDate(x.getDate() + n);
	return x;
}

export function events(start: Date, days: number): Promise<CalEvent[]> {
	return api.get(`/calendar/events?start=${ymd(start)}&end=${ymd(addDays(start, days))}`);
}

/** Group events by local day (YYYY-MM-DD). Multi-day all-day entries show on each day. */
export function byDay(list: CalEvent[], from: Date, days: number): Map<string, CalEvent[]> {
	const out = new Map<string, CalEvent[]>();
	for (let i = 0; i < days; i++) out.set(ymd(addDays(from, i)), []);
	for (const e of list) {
		if (e.all_day) {
			for (let d = new Date(e.start + 'T00:00'); ymd(d) < e.end; d = addDays(d, 1)) out.get(ymd(d))?.push(e);
		} else {
			out.get(e.start.slice(0, 10))?.push(e);
		}
	}
	return out;
}

export const time = (e: CalEvent) => (e.all_day ? '' : e.start.slice(11, 16));
