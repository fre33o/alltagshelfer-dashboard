<script lang="ts">
	import { goto } from '$app/navigation';
	import { api } from '#lib/api';
	import { i18n, locale, setLang, t } from '#lib/i18n/index.svelte';
	import { session } from '#lib/me.svelte';
	import { TILES } from '#lib/modules';

	// Home screen: one tile per module the person may use, in the order from the backend.
	const today = $derived(new Date().toLocaleDateString(locale(), { weekday: 'long', day: 'numeric', month: 'long' }));
	let menu = $state(false);

	async function logout() {
		await api.post('/auth/logout').catch(() => {});
		session.me = null;
		session.loaded = false;
		goto('/login');
	}
</script>

{#if session.me}
	<div class="page">
		<header>
			<div class="grow">
				<div class="muted">{today}</div>
				<h1>{session.me.household}</h1>
			</div>
			<button class="avatar" style:background={session.me.color} onclick={() => (menu = !menu)} aria-expanded={menu} aria-label={session.me.name}>
				{session.me.name.slice(0, 1)}
			</button>
		</header>

		{#if menu}
			<div class="card menu">
				<div class="row">
					<span class="grow">{t('language')}</span>
					<div class="seg">
						<button class:on={i18n.lang === 'de'} onclick={() => setLang('de')}>Deutsch</button>
						<button class:on={i18n.lang === 'en'} onclick={() => setLang('en')}>English</button>
					</div>
				</div>
				<button class="btn ghost" onclick={logout}>{t('logout')}</button>
			</div>
		{/if}

		<main>
			{#each session.me.modules as m (m)}
				{@const Tile = TILES[m]}
				{#if Tile}<Tile />{/if}
			{/each}
		</main>
	</div>
{/if}

<style>
	header {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 8px 0 16px;
	}
	h1 {
		margin: 2px 0 0;
		font-size: 1.6rem;
	}
	.grow {
		flex: 1;
	}
	.avatar {
		width: 44px;
		height: 44px;
		border-radius: 50%;
		border: 0;
		color: var(--on-accent);
		font-weight: 700;
		font-size: 1.1rem;
		cursor: pointer;
	}
	.menu {
		display: grid;
		gap: 12px;
		margin-bottom: 12px;
	}
	.seg {
		display: flex;
		background: var(--inset);
		border-radius: 999px;
		padding: 3px;
	}
	.seg button {
		border: 0;
		background: none;
		border-radius: 999px;
		padding: 8px 14px;
		cursor: pointer;
	}
	.seg .on {
		background: var(--accent);
		color: var(--on-accent);
		font-weight: 600;
	}
	main {
		display: grid;
		gap: var(--gap);
	}
</style>
