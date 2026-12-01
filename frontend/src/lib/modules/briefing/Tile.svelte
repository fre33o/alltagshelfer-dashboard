<script lang="ts">
	import { api } from '#lib/api';
	import { i18n, t } from '#lib/i18n/index.svelte';

	// Short daily summary written from all modules (by the AI if a key is set).
	let b = $state<{ text: string; created: string } | null>(null);
	let busy = $state(false);
	let failed = $state(false);

	async function load(refresh = false) {
		busy = true;
		try {
			b = await api.get(`/briefing${refresh ? '?refresh=true' : ''}`);
			failed = false;
		} catch {
			failed = true;
		}
		busy = false;
	}

	// reload when the language changes (the briefing is written in the chosen language)
	$effect(() => {
		void i18n.lang;
		load();
	});
</script>

<div class="card">
	<div class="row head">
		<span class="label grow">{t('m_briefing')}</span>
		<button class="refresh" onclick={() => load(true)} disabled={busy} aria-label={t('b_refresh')}>↻</button>
	</div>
	{#if b}
		<p>{b.text}</p>
		<span class="muted small">{t('b_from')} {b.created.slice(11, 16)}</span>
	{:else}
		<span class="muted">{failed ? t('error') : t('loading')}</span>
	{/if}
</div>

<style>
	.head {
		margin-bottom: 6px;
	}
	.grow {
		flex: 1;
	}
	p {
		margin: 0 0 6px;
		white-space: pre-line;
		line-height: 1.45;
	}
	.small {
		font-size: 0.8rem;
	}
	.refresh {
		width: 40px;
		height: 40px;
		border: 0;
		border-radius: 999px;
		background: var(--card-2);
		cursor: pointer;
	}
</style>
