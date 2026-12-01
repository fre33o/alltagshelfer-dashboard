// Registry of frontend modules: which tile shows on the home screen for which backend module.
// To add a module: create src/lib/modules/<id>/Tile.svelte (+ a page under src/routes/<id>/) and add it here.
// The home screen shows tiles in the order the backend sends in /api/me (only modules the person may use).
import type { Component } from 'svelte';
import BriefingTile from './briefing/Tile.svelte';
import CalendarTile from './calendar/Tile.svelte';
import ChatTile from './chat/Tile.svelte';
import NotesTile from './notes/Tile.svelte';
import ShoppingTile from './shopping/Tile.svelte';
import WeatherTile from './weather/Tile.svelte';

export const TILES: Record<string, Component> = {
	weather: WeatherTile,
	briefing: BriefingTile,
	calendar: CalendarTile,
	shopping: ShoppingTile,
	notes: NotesTile,
	chat: ChatTile
	// voice has no tile: it adds the microphone to the chat page
};
