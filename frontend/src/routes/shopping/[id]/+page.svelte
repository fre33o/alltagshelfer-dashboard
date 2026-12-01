<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { api } from '#lib/api';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Sheet from '#lib/components/Sheet.svelte';
	import { t } from '#lib/i18n/index.svelte';
	import ListForm from '#lib/modules/shopping/ListForm.svelte';
	import { CAT_ICON, type Category, type Item, type ShopList } from '#lib/modules/shopping/shopping';

	// One list: open items in route order (tap = bought), recently bought below (tap = back on the list).
	type Data = { list: ShopList; open: Item[]; recent: Item[] };
	let data = $state<Data | null>(null);
	let failed = $state(false);
	let name = $state('');
	let settings = $state(false);
	let catItem = $state<Item | null>(null);
	let catOpen = $state(false);
	const id = $derived(page.params.id);

	async function load() {
		try {
			data = await api.get<Data>(`/shopping/lists/${id}/items`);
			failed = false;
		} catch {
			failed = true;
		}
	}
	$effect(() => {
		void id;
		load();
	});

	async function add(e: SubmitEvent) {
		e.preventDefault();
		const n = name.trim();
		if (!n) return;
		name = '';
		await api.post(`/shopping/lists/${id}/items`, { name: n });
		load();
	}

	async function toggle(i: Item) {
		if (data) {
			// optimistic: move right away, the server confirms in the background
			if (i.open) {
				data.open = data.open.filter((x) => x.id !== i.id);
				data.recent = [{ ...i, open: false }, ...data.recent];
			} else {
				data.recent = data.recent.filter((x) => x.id !== i.id);
				data.open = [...data.open, { ...i, open: true }];
			}
		}
		await api.patch(`/shopping/lists/${id}/items/${i.id}`, { open: !i.open }).catch(() => {});
		load();
	}

	// long press on an item: change its category
	let timer: ReturnType<typeof setTimeout> | undefined;
	let longPressed = false;
	function pressStart(i: Item) {
		longPressed = false;
		timer = setTimeout(() => {
			longPressed = true;
			catItem = i;
			catOpen = true;
		}, 550);
	}
	function pressEnd() {
		clearTimeout(timer);
	}
	function tap(i: Item) {
		if (!longPressed) toggle(i);
	}
	async function setCat(c: Category) {
		if (!catItem) return;
		await api.put('/shopping/category', { name: catItem.name, category: c });
		catOpen = false;
		load();
	}
</script>

<div class="page">
	<PageHeader title={data?.list.name ?? t('m_shopping')} back="/shopping">
		{#snippet actions()}
			<button class="btn ghost" onclick={() => (settings = true)} aria-label={t('edit')}>⚙︎</button>
		{/snippet}
	</PageHeader>

	<form class="add" onsubmit={add}>
		<input class="field" bind:value={name} placeholder={t('s_add_placeholder')} maxlength="120" enterkeyhint="done" />
		<button class="btn" aria-label={t('add')}>+</button>
	</form>

	{#if data}
		{#if data.open.length === 0}<p class="muted">{t('s_empty')}</p>{/if}
		<div class="grid">
			{#each data.open as i (i.id)}
				<button
					class="tile open"
					onclick={() => tap(i)}
					onpointerdown={() => pressStart(i)}
					onpointerup={pressEnd}
					onpointerleave={pressEnd}
					oncontextmenu={(e) => e.preventDefault()}
				>
					<span class="ic" aria-hidden="true">{CAT_ICON[i.category]}</span>
					<span class="nm">{i.name}</span>
					{#if i.note}<span class="note">{i.note}</span>{/if}
				</button>
			{/each}
		</div>

		{#if data.recent.length}
			<h2 class="label">{t('s_recent')}</h2>
			<div class="grid">
				{#each data.recent as i (i.id)}
					<button class="tile" onclick={() => tap(i)} onpointerdown={() => pressStart(i)} onpointerup={pressEnd} onpointerleave={pressEnd}>
						<span class="ic" aria-hidden="true">{CAT_ICON[i.category]}</span>
						<span class="nm">{i.name}</span>
					</button>
				{/each}
			</div>
		{/if}
	{:else}
		<p class="muted">{failed ? t('error') : t('loading')}</p>
	{/if}
</div>

<Sheet bind:open={settings} title={t('edit')}>
	{#if data}
		<ListForm
			list={data.list}
			onDone={(newId) => {
				settings = false;
				if (newId) load();
				else goto('/shopping');
			}}
		/>
	{/if}
</Sheet>

<Sheet bind:open={catOpen} title={`${t('s_category')}: ${catItem?.name ?? ''}`}>
	<div class="cats">
		{#each Object.keys(CAT_ICON) as c (c)}
			<button class="btn ghost" class:on={catItem?.category === c} onclick={() => setCat(c as Category)}>
				{CAT_ICON[c as Category]} {t(`cat_${c}` as never)}
			</button>
		{/each}
	</div>
</Sheet>

<style>
	.add {
		display: flex;
		gap: 8px;
		margin: 4px 0 16px;
	}
	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(96px, 1fr));
		gap: 8px;
	}
	.tile {
		display: grid;
		justify-items: center;
		align-content: center;
		gap: 4px;
		min-height: 96px;
		padding: 8px;
		border: 1px solid var(--border);
		border-radius: var(--radius-s);
		background: var(--card);
		cursor: pointer;
		user-select: none;
		-webkit-user-select: none;
		-webkit-touch-callout: none;
	}
	.tile.open {
		background: var(--accent-soft);
		border-color: var(--accent);
	}
	.ic {
		font-size: 1.8rem;
	}
	.nm {
		font-weight: 600;
		text-align: center;
		word-break: break-word;
	}
	.note {
		font-size: 0.8rem;
		color: var(--text-3);
	}
	h2 {
		margin: 24px 0 8px;
	}
	.cats {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 8px;
	}
	.cats .on {
		outline: 2px solid var(--accent);
	}
</style>
