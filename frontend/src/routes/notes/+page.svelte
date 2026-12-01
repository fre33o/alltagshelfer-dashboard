<script lang="ts">
	import { onMount } from 'svelte';
	import { api } from '#lib/api';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { locale, t } from '#lib/i18n/index.svelte';

	type Note = { id: string; time: string; text: string };
	let notes = $state<Note[] | null>(null);
	let text = $state('');
	let copied = $state('');
	let asking = $state('');

	async function load() {
		notes = await api.get<Note[]>('/notes').catch(() => []);
	}
	onMount(load);

	async function add(e: SubmitEvent) {
		e.preventDefault();
		if (!text.trim()) return;
		await api.post('/notes', { text });
		text = '';
		load();
	}

	async function copy(n: Note) {
		await navigator.clipboard?.writeText(n.text).catch(() => {});
		copied = n.id;
		setTimeout(() => (copied = ''), 1500);
	}

	async function remove(n: Note) {
		if (asking !== n.id) {
			asking = n.id;
			return;
		}
		await api.del(`/notes/${n.id}`);
		asking = '';
		load();
	}

	const when = (s: string) =>
		new Date(s.replace(' ', 'T')).toLocaleString(locale(), { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
</script>

<div class="page">
	<PageHeader title={t('m_notes')} />
	<form class="new" onsubmit={add}>
		<textarea class="field" bind:value={text} rows="3" placeholder={t('n_placeholder')} maxlength="10000"></textarea>
		<button class="btn">{t('save')}</button>
	</form>
	{#if notes}
		{#if !notes.length}<p class="muted">{t('n_empty')}</p>{/if}
		{#each notes as n (n.id)}
			<article class="card">
				<div class="meta">
					<span class="muted">{when(n.time)}</span>
					<span class="grow"></span>
					<button class="link" onclick={() => copy(n)}>{copied === n.id ? t('n_copied') : t('n_copy')}</button>
					<button class="link danger" onclick={() => remove(n)}>{asking === n.id ? `${t('delete')}?` : t('delete')}</button>
				</div>
				<p>{n.text}</p>
			</article>
		{/each}
	{:else}
		<p class="muted">{t('loading')}</p>
	{/if}
</div>

<style>
	.new {
		display: grid;
		gap: 8px;
		margin-bottom: 16px;
	}
	textarea {
		resize: vertical;
	}
	article {
		margin-bottom: 8px;
	}
	.meta {
		display: flex;
		align-items: center;
		gap: 4px;
	}
	.grow {
		flex: 1;
	}
	.link {
		border: 0;
		background: none;
		color: var(--accent);
		padding: 8px;
		cursor: pointer;
		min-height: 40px;
	}
	.link.danger {
		color: var(--danger);
	}
	p {
		margin: 6px 0 0;
		white-space: pre-line;
	}
</style>
