<script lang="ts">
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';
	import { api } from '#lib/api';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Sheet from '#lib/components/Sheet.svelte';
	import { t } from '#lib/i18n/index.svelte';
	import ListForm from '#lib/modules/shopping/ListForm.svelte';
	import type { ShopList } from '#lib/modules/shopping/shopping';

	let lists = $state<ShopList[] | null>(null);
	let sheet = $state(false);

	onMount(async () => {
		lists = await api.get<ShopList[]>('/shopping/lists').catch(() => []);
	});
</script>

<div class="page">
	<PageHeader title={t('m_shopping')}>
		{#snippet actions()}
			<button class="btn" onclick={() => (sheet = true)} aria-label={t('s_new_list')}>+</button>
		{/snippet}
	</PageHeader>
	{#if lists}
		<div class="lists">
			{#each lists as l (l.id)}
				<a class="card item" href={`/shopping/${l.id}`}>
					<span class="ic" aria-hidden="true">{l.icon ?? '🛒'}</span>
					<span class="grow">{l.name}{l.private ? ' 🔒' : ''}</span>
					<span class="muted">{l.open ?? 0} {t('s_open')}</span>
				</a>
			{/each}
		</div>
	{:else}
		<p class="muted">{t('loading')}</p>
	{/if}
</div>

<Sheet bind:open={sheet} title={t('s_new_list')}>
	<ListForm onDone={(id) => id && goto(`/shopping/${id}`)} />
</Sheet>

<style>
	.lists {
		display: grid;
		gap: 8px;
	}
	.item {
		display: flex;
		align-items: center;
		gap: 12px;
		color: inherit;
		text-decoration: none;
	}
	.ic {
		font-size: 1.5rem;
	}
	.grow {
		flex: 1;
		font-weight: 600;
	}
</style>
