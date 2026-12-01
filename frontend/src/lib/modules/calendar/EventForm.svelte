<script lang="ts">
	import { api } from '#lib/api';
	import { t } from '#lib/i18n/index.svelte';
	import type { CalDef, CalEvent } from './calendar';

	// Create or edit an event/reminder. onDone is called after save or delete.
	let {
		cals,
		defaultCal,
		event = null,
		date,
		onDone
	}: { cals: CalDef[]; defaultCal: string; event?: CalEvent | null; date: string; onDone: () => void } = $props();

	// the form works on a copy of the initial values (the sheet re-creates it via {#key})
	// svelte-ignore state_referenced_locally
	const init = event;
	let title = $state(init?.title ?? '');
	let kind = $state<'event' | 'reminder'>(init?.kind ?? 'event');
	let allDay = $state(init?.all_day ?? false);
	// svelte-ignore state_referenced_locally
	let day = $state(init ? init.start.slice(0, 10) : date);
	let from = $state(init && !init.all_day ? init.start.slice(11, 16) : '09:00');
	let to = $state(init && !init.all_day ? init.end.slice(11, 16) : '10:00');
	// svelte-ignore state_referenced_locally
	let calendar = $state(init?.calendar ?? defaultCal);
	let location = $state(init?.location ?? '');
	let freq = $state<string>(init?.repeat && init.repeat.freq !== 'custom' ? init.repeat.freq : '');
	let interval = $state(init?.repeat?.interval ?? 1);
	let until = $state(init?.repeat?.until ?? '');
	let busy = $state(false);
	let err = $state('');
	let asking = $state(false);

	async function save(e: SubmitEvent) {
		e.preventDefault();
		busy = true;
		err = '';
		const body = {
			title,
			kind,
			calendar,
			all_day: allDay,
			start: allDay ? day : `${day}T${from}:00`,
			end: allDay ? day : `${day}T${to < from ? from : to}:00`,
			location: location || null,
			repeat: freq ? { freq, interval, until: until || null } : null
		};
		try {
			if (init) await api.put(`/calendar/events/${init.id}`, body);
			else await api.post('/calendar/events', body);
			onDone();
		} catch {
			err = t('error');
		}
		busy = false;
	}

	async function remove() {
		if (!init) return;
		busy = true;
		try {
			await api.del(`/calendar/events/${init.id}`);
			onDone();
		} catch {
			err = t('error');
		}
		busy = false;
	}
</script>

<form onsubmit={save}>
	<div class="seg" role="radiogroup">
		<button type="button" class:on={kind === 'event'} onclick={() => (kind = 'event')}>{t('c_event')}</button>
		<button type="button" class:on={kind === 'reminder'} onclick={() => (kind = 'reminder')}>{t('c_reminder')}</button>
	</div>
	<label>
		<span class="label">{t('c_title')}</span>
		<input class="field" bind:value={title} required maxlength="300" />
	</label>
	<div class="row2">
		<label>
			<span class="label">{t('c_date')}</span>
			<input class="field" type="date" bind:value={day} required />
		</label>
		<label class="check"><input type="checkbox" bind:checked={allDay} /> {t('c_all_day')}</label>
	</div>
	{#if !allDay}
		<div class="row2">
			<label><span class="label">{t('c_start')}</span><input class="field" type="time" bind:value={from} required /></label>
			<label><span class="label">{t('c_end')}</span><input class="field" type="time" bind:value={to} /></label>
		</div>
	{/if}
	<label>
		<span class="label">{t('c_calendar')}</span>
		<select class="field" bind:value={calendar}>
			{#each cals as c (c.id)}<option value={c.id}>{c.name}</option>{/each}
		</select>
	</label>
	<label>
		<span class="label">{t('c_location')}</span>
		<input class="field" bind:value={location} maxlength="300" />
	</label>
	<div class="row2">
		<label>
			<span class="label">{t('c_repeat')}</span>
			<select class="field" bind:value={freq}>
				<option value="">{t('c_repeat_none')}</option>
				<option value="daily">{t('c_repeat_daily')}</option>
				<option value="weekly">{t('c_repeat_weekly')}</option>
				<option value="monthly">{t('c_repeat_monthly')}</option>
				<option value="yearly">{t('c_repeat_yearly')}</option>
			</select>
		</label>
		{#if freq}
			<label><span class="label">{t('c_every')}</span><input class="field" type="number" min="1" max="99" bind:value={interval} /></label>
			<label><span class="label">{t('c_until')}</span><input class="field" type="date" bind:value={until} /></label>
		{/if}
	</div>
	{#if init?.repeat}<p class="muted">{t('c_series_hint')}</p>{/if}
	{#if err}<p class="error">{err}</p>{/if}
	<div class="actions">
		{#if init}
			{#if asking}
				<button type="button" class="btn danger" onclick={remove} disabled={busy}>{t('c_delete_ask')}</button>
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
	.row2 {
		display: flex;
		gap: 10px;
		align-items: end;
	}
	.row2 > * {
		flex: 1;
	}
	.check {
		display: flex;
		align-items: center;
		gap: 8px;
		min-height: 44px;
	}
	.seg {
		display: flex;
		background: var(--inset);
		border-radius: 999px;
		padding: 3px;
	}
	.seg button {
		flex: 1;
		border: 0;
		background: none;
		border-radius: 999px;
		padding: 9px;
		cursor: pointer;
	}
	.seg .on {
		background: var(--accent);
		color: var(--on-accent);
		font-weight: 600;
	}
	.actions {
		display: flex;
		gap: 8px;
		align-items: center;
	}
	.grow {
		flex: 1;
	}
</style>
