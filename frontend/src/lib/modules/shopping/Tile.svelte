<script lang="ts">
	import { onMount } from 'svelte';
	import { api } from '#lib/api';
	import { t } from '#lib/i18n/index.svelte';
	import type { ShopList } from './shopping';

	let lists = $state<ShopList[] | null>(null);
	let failed = $state(false);

	onMount(async () => {
		try {
			lists = await api.get<ShopList[]>('/shopping/lists');
		} catch {
			failed = true;
		}
	});
</script>

<div class="card">
	<a class="label head" href="/shopping">{t('m_shopping')}</a>
	{#if lists}
		<div class="chips">
			{#each lists as l (l.id)}
				<a class="chip" href={`/shopping/${l.id}`}>
					<span aria-hidden="true">{l.icon ?? '🛒'}</span>
					<span>{l.name}</span>
					{#if l.open}<span class="count">{l.open}</span>{/if}
				</a>
			{/each}
		</div>
	{:else}
		<span class="muted">{failed ? t('error') : t('loading')}</span>
	{/if}
</div>

<style>
	.head {
		display: block;
		text-decoration: none;
		margin-bottom: 10px;
	}
	.chips {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
	}
	.chip {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 9px 12px;
		min-height: 44px;
		border-radius: 999px;
		background: var(--card-2);
		color: inherit;
		text-decoration: none;
	}
	.count {
		min-width: 1.6em;
		padding: 0 6px;
		border-radius: 999px;
		background: var(--accent);
		color: var(--on-accent);
		font-weight: 700;
		font-size: 0.85rem;
		text-align: center;
	}
</style>
