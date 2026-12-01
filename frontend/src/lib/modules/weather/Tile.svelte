<script lang="ts">
	import { onMount } from 'svelte';
	import { api } from '#lib/api';
	import { t } from '#lib/i18n/index.svelte';
	import { icon, type Place } from './weather';

	let places = $state<Place[] | null>(null);
	let failed = $state(false);

	onMount(async () => {
		try {
			places = await api.get<Place[]>('/weather');
		} catch {
			failed = true;
		}
	});
</script>

<div class="grid">
	{#if places}
		{#each places as p (p.id)}
			<a class="card place" href={`/weather/${p.id}`}>
				<span class="label">{p.name}</span>
				{#if p.error}
					<span class="muted">–</span>
				{:else}
					<span class="now"><span aria-hidden="true">{icon(p.condition, p.is_day)}</span> {Math.round(p.temp ?? 0)}°</span>
					<span class="muted">{t(`w_${p.condition}` as never)} · {Math.round(p.min ?? 0)}° / {Math.round(p.max ?? 0)}°</span>
				{/if}
			</a>
		{/each}
	{:else}
		<div class="card place muted">{failed ? t('error') : t('loading')}</div>
	{/if}
</div>

<style>
	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
		gap: var(--gap);
	}
	.place {
		display: flex;
		flex-direction: column;
		gap: 2px;
		color: inherit;
		text-decoration: none;
	}
	.now {
		font-size: 2rem;
		font-weight: 700;
	}
</style>
