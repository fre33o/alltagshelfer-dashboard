<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import '@fontsource-variable/manrope';
	import '#lib/theme.css';
	import { loadMe, session } from '#lib/me.svelte';

	let { children } = $props();

	// Load the person once; without a session go to /login.
	$effect(() => {
		if (session.loaded) return;
		loadMe().then((me) => {
			if (!me && page.url.pathname !== '/login') goto('/login');
		});
	});

	if ('serviceWorker' in navigator && !import.meta.env.DEV) {
		navigator.serviceWorker.register('/service-worker.js', { type: 'module' }).catch(() => {});
	}
</script>

{#if session.loaded || page.url.pathname === '/login'}
	{@render children()}
{/if}
