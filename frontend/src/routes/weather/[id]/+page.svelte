<script lang="ts">
	import { page } from '$app/state';
	import { api } from '#lib/api';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { locale, t } from '#lib/i18n/index.svelte';
	import { icon, type WeatherDetail } from '#lib/modules/weather/weather';

	let w = $state<WeatherDetail | null>(null);
	let failed = $state(false);

	$effect(() => {
		const id = page.params.id;
		api.get<WeatherDetail>(`/weather/${id}`).then(
			(d) => (w = d),
			() => (failed = true)
		);
	});

	const day = (d: string) => new Date(d + 'T12:00').toLocaleDateString(locale(), { weekday: 'short', day: 'numeric' });
</script>

<div class="page">
	<PageHeader title={w?.name ?? t('m_weather')} />
	{#if w}
		<div class="card hero">
			<div class="big"><span aria-hidden="true">{icon(w.condition, w.is_day)}</span> {Math.round(w.temp ?? 0)}°</div>
			<div>{t(`w_${w.condition}` as never)}</div>
			<div class="muted">
				{t('w_feels')} {Math.round(w.feels_like)}° · {t('w_humidity')} {w.humidity}% · {t('w_wind')} {Math.round(w.wind)} km/h
			</div>
		</div>

		<h2 class="label">{t('w_next_hours')}</h2>
		<div class="hours">
			{#each w.hourly as h (h.time)}
				<div class="hour">
					<span class="muted">{h.time.slice(11, 16)}</span>
					<span aria-hidden="true">{icon(h.condition)}</span>
					<strong>{Math.round(h.temp)}°</strong>
					<span class="rain">{h.rain_chance ? `${h.rain_chance}%` : ''}</span>
				</div>
			{/each}
		</div>

		<h2 class="label">{t('w_next_days')}</h2>
		<div class="card days">
			{#each w.daily as d (d.date)}
				<div class="dayrow">
					<span class="d">{day(d.date)}</span>
					<span aria-hidden="true">{icon(d.condition)}</span>
					<span class="muted grow">{t(`w_${d.condition}` as never)}</span>
					<span class="rain">{d.rain_chance ? `${d.rain_chance}%` : ''}</span>
					<span>{Math.round(d.min)}° / <strong>{Math.round(d.max)}°</strong></span>
				</div>
			{/each}
		</div>
	{:else}
		<p class="muted">{failed ? t('error') : t('loading')}</p>
	{/if}
</div>

<style>
	.hero {
		display: grid;
		gap: 4px;
	}
	.big {
		font-size: 3rem;
		font-weight: 700;
	}
	h2 {
		margin: 20px 0 8px;
	}
	.hours {
		display: flex;
		gap: 8px;
		overflow-x: auto;
		padding-bottom: 4px;
	}
	.hour {
		display: grid;
		justify-items: center;
		gap: 4px;
		min-width: 56px;
		padding: 10px 6px;
		border-radius: var(--radius-s);
		background: var(--card);
		border: 1px solid var(--border);
	}
	.rain {
		color: var(--accent);
		font-size: 0.8rem;
		min-height: 1em;
	}
	.days {
		display: grid;
		gap: 10px;
	}
	.dayrow {
		display: flex;
		gap: 10px;
		align-items: center;
	}
	.d {
		width: 4.5em;
	}
	.grow {
		flex: 1;
	}
</style>
