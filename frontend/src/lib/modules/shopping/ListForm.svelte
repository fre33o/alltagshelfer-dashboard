<script lang="ts">
	import { api } from '#lib/api';
	import { t } from '#lib/i18n/index.svelte';
	import { CAT_ICON, LIST_ICONS, type Category, type ShopList } from './shopping';

	// Create or edit a list, incl. walking route (order of categories).
	let { list = null, onDone }: { list?: ShopList | null; onDone: (id?: string) => void } = $props();

	// the form works on a copy of the initial values (the sheet re-creates it via {#key})
	// svelte-ignore state_referenced_locally
	const init = list;
	let name = $state(init?.name ?? '');
	let priv = $state(init?.private ?? false);
	let icon = $state(init?.icon ?? '🛒');
	let template = $state(init?.template ?? 'supermarket');
	let route = $state<Category[]>(init ? [...init.route] : []);
	let custom = $state(init?.custom_route ?? false);
	let busy = $state(false);
	let err = $state('');
	let asking = $state(false);

	function move(i: number, d: number) {
		const j = i + d;
		if (j < 0 || j >= route.length) return;
		[route[i], route[j]] = [route[j], route[i]];
		custom = true;
	}

	async function save(e: SubmitEvent) {
		e.preventDefault();
		busy = true;
		const body = { name, private: priv, icon, template };
		try {
			let id = init?.id;
			if (id) await api.put(`/shopping/lists/${id}`, body);
			else id = (await api.post<ShopList>('/shopping/lists', body)).id;
			if (init) await api.put(`/shopping/lists/${id}/route`, { route: custom ? route : null });
			onDone(id);
		} catch {
			err = t('error');
		}
		busy = false;
	}

	async function remove() {
		if (!init) return;
		await api.del(`/shopping/lists/${init.id}`);
		onDone();
	}
</script>

<form onsubmit={save}>
	<label><span class="label">{t('s_list_name')}</span><input class="field" bind:value={name} required maxlength="60" /></label>
	<div class="icons" role="radiogroup">
		{#each LIST_ICONS as i (i)}
			<button type="button" class:on={icon === i} onclick={() => (icon = i)} aria-label={i}>{i}</button>
		{/each}
	</div>
	<label class="check"><input type="checkbox" bind:checked={priv} /> {t('s_private')}</label>
	<label>
		<span class="label">{t('s_template')}</span>
		<select class="field" bind:value={template} onchange={() => (custom = false)}>
			<option value="discounter">{t('t_discounter')}</option>
			<option value="supermarket">{t('t_supermarket')}</option>
			<option value="drugstore">{t('t_drugstore')}</option>
		</select>
	</label>
	{#if init}
		<div>
			<span class="label">{t('s_route')}</span>
			<p class="muted">{t('s_route_hint')}</p>
			{#if custom}<button type="button" class="btn ghost" onclick={() => (custom = false)}>{t('s_route_reset')}</button>{/if}
			<ol class="route">
				{#each route as c, i (c)}
					<li>
						<span aria-hidden="true">{CAT_ICON[c]}</span>
						<span class="grow">{t(`cat_${c}` as never)}</span>
						<button type="button" onclick={() => move(i, -1)} aria-label="up">▲</button>
						<button type="button" onclick={() => move(i, 1)} aria-label="down">▼</button>
					</li>
				{/each}
			</ol>
		</div>
	{/if}
	{#if err}<p class="error">{err}</p>{/if}
	<div class="row">
		{#if init}
			{#if asking}
				<button type="button" class="btn danger" onclick={remove}>{t('s_delete_list_ask')}</button>
			{:else}
				<button type="button" class="btn danger" onclick={() => (asking = true)}>{t('delete')}</button>
			{/if}
		{/if}
		<span class="grow"></span>
		<button class="btn" disabled={busy}>{t('save')}</button>
	</div>
</form>

<style>
	form {
		display: grid;
		gap: 12px;
	}
	label {
		display: grid;
		gap: 4px;
	}
	.check {
		display: flex;
		align-items: center;
		gap: 8px;
		min-height: 44px;
	}
	.icons {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
	}
	.icons button {
		width: 44px;
		height: 44px;
		border-radius: 12px;
		border: 1px solid var(--border);
		background: var(--inset);
		font-size: 1.3rem;
		cursor: pointer;
	}
	.icons .on {
		outline: 2px solid var(--accent);
	}
	.route {
		list-style: none;
		padding: 0;
		margin: 8px 0 0;
		display: grid;
		gap: 4px;
	}
	.route li {
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 4px 8px;
		border-radius: var(--radius-s);
		background: var(--inset);
	}
	.route button {
		width: 40px;
		height: 40px;
		border: 0;
		background: none;
		cursor: pointer;
		color: var(--text-2);
	}
	.grow {
		flex: 1;
	}
</style>
