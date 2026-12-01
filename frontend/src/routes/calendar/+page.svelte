<script lang="ts">
	import { onMount } from 'svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Sheet from '#lib/components/Sheet.svelte';
	import { locale, t } from '#lib/i18n/index.svelte';
	import EventForm from '#lib/modules/calendar/EventForm.svelte';
	import { byDay, calendars, events, time, ymd, type CalDef, type CalEvent } from '#lib/modules/calendar/calendar';

	// Agenda: the next days as a list, more on demand. Tap an entry to edit, + to add.
	let span = $state(14);
	let days = $state<[string, CalEvent[]][] | null>(null);
	let cals = $state<CalDef[]>([]);
	let defaultCal = $state('');
	let failed = $state(false);
	let sheet = $state(false);
	let editing = $state<CalEvent | null>(null);
	let formDate = $state(ymd(new Date()));
	let formKey = $state(0);

	async function load() {
		try {
			const today = new Date();
			const [list, c] = await Promise.all([events(today, span), calendars()]);
			cals = c.calendars;
			defaultCal = c.default;
			days = [...byDay(list, today, span)];
			failed = false;
		} catch {
			failed = true;
		}
	}
	onMount(load);

	const color = (id: string) => cals.find((c) => c.id === id)?.color ?? 'var(--accent)';
	const label = (d: string, i: number) =>
		i === 0 ? t('today') : i === 1 ? t('tomorrow') : new Date(d + 'T12:00').toLocaleDateString(locale(), { weekday: 'long', day: 'numeric', month: 'long' });

	function open(e: CalEvent | null, d = ymd(new Date())) {
		editing = e;
		formDate = d;
		formKey++;
		sheet = true;
	}
	function done() {
		sheet = false;
		load();
	}
</script>

<div class="page">
	<PageHeader title={t('m_calendar')}>
		{#snippet actions()}
			<button class="btn" onclick={() => open(null)} aria-label={t('c_new')}>+</button>
		{/snippet}
	</PageHeader>

	{#if days}
		{#each days as [d, list], i (d)}
			{#if list.length || i < 2}
				<section>
					<h2 class="label">{label(d, i)}</h2>
					{#if !list.length}<p class="muted">{t('nothing')}</p>{/if}
					{#each list as e (e.id + e.start)}
						<button class="card ev" onclick={() => open(e)}>
							<span class="bar" style:background={color(e.calendar)}></span>
							<span class="tm">{e.kind === 'reminder' ? '🔔' : time(e)}</span>
							<span class="txt">
								<strong>{e.title}</strong>
								{#if e.location}<span class="muted">{e.location}</span>{/if}
							</span>
							{#if e.repeat}<span class="muted" aria-hidden="true">↻</span>{/if}
						</button>
					{/each}
				</section>
			{/if}
		{/each}
		<button class="btn ghost more" onclick={() => ((span += 30), load())}>{t('c_more_days')}</button>
	{:else}
		<p class="muted">{failed ? t('error') : t('loading')}</p>
	{/if}
</div>

<Sheet bind:open={sheet} title={editing ? t('edit') : t('c_new')}>
	{#key formKey}
		<EventForm {cals} {defaultCal} event={editing} date={formDate} onDone={done} />
	{/key}
</Sheet>

<style>
	section {
		margin-top: 16px;
		display: grid;
		gap: 8px;
	}
	h2 {
		margin: 0;
	}
	.ev {
		display: flex;
		align-items: center;
		gap: 10px;
		width: 100%;
		text-align: left;
		cursor: pointer;
		padding: 12px;
	}
	.bar {
		width: 4px;
		align-self: stretch;
		border-radius: 2px;
	}
	.tm {
		width: 3em;
		color: var(--text-3);
		font-variant-numeric: tabular-nums;
	}
	.txt {
		display: grid;
		flex: 1;
	}
	.more {
		margin-top: 20px;
		width: 100%;
	}
</style>
