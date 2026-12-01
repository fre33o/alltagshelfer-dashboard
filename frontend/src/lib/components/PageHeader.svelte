<script lang="ts">
	import type { Snippet } from 'svelte';
	import { t } from '#lib/i18n/index.svelte';

	// Header for sub pages: back arrow, title, optional actions on the right.
	let { title, back = '/', actions }: { title: string; back?: string; actions?: Snippet } = $props();
</script>

<header>
	<a class="back" href={back} aria-label={t('back')}>
		<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"
			><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" /></svg
		>
	</a>
	<h1>{title}</h1>
	<div class="actions">{@render actions?.()}</div>
</header>

<style>
	header {
		position: sticky;
		top: 0;
		z-index: 5;
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 10px 0;
		background: var(--bg);
	}
	.back {
		display: grid;
		place-items: center;
		width: 44px;
		height: 44px;
		border-radius: 999px;
		color: var(--text-1);
		background: var(--card);
	}
	h1 {
		flex: 1;
		margin: 0;
		font-size: 1.3rem;
		font-weight: 700;
	}
	.actions {
		display: flex;
		gap: 8px;
	}
</style>
