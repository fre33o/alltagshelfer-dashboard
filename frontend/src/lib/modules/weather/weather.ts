export type Condition =
	| 'clear'
	| 'mostly_clear'
	| 'partly_cloudy'
	| 'cloudy'
	| 'fog'
	| 'drizzle'
	| 'rain'
	| 'heavy_rain'
	| 'snow'
	| 'showers'
	| 'thunder'
	| 'unknown';

export type Place = {
	id: string;
	name: string;
	temp?: number;
	min?: number;
	max?: number;
	condition: Condition;
	is_day: boolean;
	error?: boolean;
};

export type WeatherDetail = Place & {
	feels_like: number;
	humidity: number;
	wind: number;
	hourly: { time: string; temp: number; condition: Condition; rain_chance: number | null }[];
	daily: { date: string; max: number; min: number; condition: Condition; rain_chance: number | null }[];
};

// Emoji are drawn by the phone itself: no icon files, no licence questions.
const ICONS: Record<Condition, [string, string]> = {
	clear: ['☀️', '🌙'],
	mostly_clear: ['🌤️', '🌙'],
	partly_cloudy: ['⛅', '☁️'],
	cloudy: ['☁️', '☁️'],
	fog: ['🌫️', '🌫️'],
	drizzle: ['🌦️', '🌧️'],
	rain: ['🌧️', '🌧️'],
	heavy_rain: ['🌧️', '🌧️'],
	snow: ['🌨️', '🌨️'],
	showers: ['🌦️', '🌧️'],
	thunder: ['⛈️', '⛈️'],
	unknown: ['·', '·']
};

export function icon(c: Condition, day = true): string {
	return (ICONS[c] ?? ICONS.unknown)[day ? 0 : 1];
}
