<script lang="ts">
	import { goto } from '$app/navigation';
	import { api, ApiError } from '#lib/api';
	import { i18n, setLang, t } from '#lib/i18n/index.svelte';
	import { loadMe } from '#lib/me.svelte';

	let user = $state('');
	let password = $state('');
	let err = $state('');
	let busy = $state(false);

	async function login(e: SubmitEvent) {
		e.preventDefault();
		busy = true;
		err = '';
		try {
			await api.post('/auth/login', { user, password });
			await loadMe();
			goto('/');
		} catch (ex) {
			err = ex instanceof ApiError && ex.status === 429 ? t('login_locked') : ex instanceof ApiError && ex.status === 0 ? t('offline') : t('login_wrong');
		}
		busy = false;
	}
</script>

<div class="page wrap">
	<form class="card" onsubmit={login}>
		<h1>{t('app_name')}</h1>
		<p class="muted">{t('login_title')}</p>
		<label>
			<span class="label">{t('login_user')}</span>
			<input class="field" bind:value={user} autocomplete="username" autocapitalize="none" required />
		</label>
		<label>
			<span class="label">{t('login_password')}</span>
			<input class="field" type="password" bind:value={password} autocomplete="current-password" required />
		</label>
		{#if err}<p class="error" role="alert">{err}</p>{/if}
		<button class="btn" disabled={busy}>{t('login_button')}</button>
		<div class="lang">
			<button type="button" class:on={i18n.lang === 'de'} onclick={() => setLang('de')}>DE</button>
			<button type="button" class:on={i18n.lang === 'en'} onclick={() => setLang('en')}>EN</button>
		</div>
	</form>
</div>

<style>
	.wrap {
		min-height: 100dvh;
		display: grid;
		place-items: center;
	}
	form {
		width: min(380px, 100%);
		display: grid;
		gap: 14px;
	}
	h1 {
		margin: 0;
	}
	p {
		margin: 0;
	}
	label {
		display: grid;
		gap: 4px;
	}
	.lang {
		display: flex;
		justify-content: center;
		gap: 4px;
	}
	.lang button {
		border: 0;
		background: none;
		padding: 8px 12px;
		cursor: pointer;
		color: var(--text-3);
	}
	.lang .on {
		color: var(--accent);
		font-weight: 700;
	}
</style>
