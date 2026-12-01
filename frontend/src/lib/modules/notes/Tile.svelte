<script lang="ts">
	import { onMount } from 'svelte';
	import { api } from '#lib/api';
	import { t } from '#lib/i18n/index.svelte';

	// Quick note field + the latest note.
	type Note = { id: string; time: string; text: string };
	let latest = $state<Note | null>(null);
	let text = $state('');
	let saved = $state(false);

	onMount(async () => {
		const list = await api.get<Note[]>('/notes').catch(() => []);
		latest = list[0] ?? null;
	});

	async function add(e: SubmitEvent) {
		e.preventDefault();
		if (!text.trim()) return;
		latest = await api.post<Note>('/notes', { text });
		text = '';
		saved = true;
		setTimeout(() => (saved = false), 1500);
	}
</script>

<div class="card">
	<a class="label head" href="/notes">{t('m_notes')}</a>
	<form class="row" onsubmit={add}>
		<input class="field" bind:value={text} placeholder={t('n_placeholder')} maxlength="10000" />
		<button class="btn" aria-label={t('add')}>{saved ? '✓' : '+'}</button>
	</form>
	{#if latest}<p class="latest"><span class="muted">{latest.time.slice(11)}</span> {latest.text}</p>{/if}
</div>

<style>
	.head {
		display: block;
		text-decoration: none;
		margin-bottom: 10px;
	}
	.latest {
		margin: 10px 0 0;
		white-space: pre-line;
		display: -webkit-box;
		-webkit-line-clamp: 2;
		line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}
</style>
