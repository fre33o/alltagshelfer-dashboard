<script lang="ts">
	import { onMount } from 'svelte';
	import { t } from '#lib/i18n/index.svelte';
	import { byDay, calendars, events, time, ymd, type CalDef, type CalEvent } from './calendar';

	// Today and tomorrow; tap opens the calendar page.
	let days = $state<[string, CalEvent[]][] | null>(null);
	let colors = $state<Record<string, string>>({});
	let failed = $state(false);

	onMount(async () => {
		try {
			const today = new Date();
			const [list, c] = await Promise.all([events(today, 2), calendars()]);
			colors = Object.fromEntries(c.calendars.map((x: CalDef) => [x.id, x.color]));
			days = [...byDay(list, today, 2)];
		} catch {
			failed = true;
		}
	});
</script>

<a class="card tile" href="/calendar">
	<span class="label">{t('m_calendar')}</span>
	{#if days}
		{#each days as [day, list], i (day)}
			<div class="day">
				<span class="dname">{i === 0 ? t('today') : t('tomorrow')}</span>
				{#if list.length === 0}
					<span class="muted">{t('nothing')}</span>
				{/if}
				{#each list as e (e.id + e.start)}
					<div class="ev">
						<span class="dot" style:background={colors[e.calendar] ?? 'var(--accent)'}></span>
						<span class="tm">{e.kind === 'reminder' ? '🔔' : time(e)}</span>
						<span class="title">{e.title}</span>
					</div>
				{/each}
			</div>
		{/each}
	{:else}
		<span class="muted">{failed ? t('error') : t('loading')}</span>
	{/if}
</a>

<style>
	.tile {
		display: grid;
		gap: 10px;
		color: inherit;
		text-decoration: none;
	}
	.day {
		display: grid;
		gap: 6px;
	}
	.dname {
		font-weight: 700;
	}
	.ev {
		display: flex;
		align-items: center;
		gap: 8px;
	}
	.dot {
		width: 8px;
		height: 8px;
		border-radius: 50%;
		flex: none;
	}
	.tm {
		width: 3em;
		color: var(--text-3);
		font-variant-numeric: tabular-nums;
	}
	.title {
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
</style>
