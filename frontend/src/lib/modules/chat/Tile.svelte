<script lang="ts">
	import { goto } from '$app/navigation';
	import { t } from '#lib/i18n/index.svelte';

	// Input bar on the home screen; sending opens the chat page with the question.
	let q = $state('');

	function send(e: SubmitEvent) {
		e.preventDefault();
		if (!q.trim()) return goto('/chat');
		goto(`/chat?q=${encodeURIComponent(q.trim())}`);
	}
</script>

<form class="card bar" onsubmit={send}>
	<input class="field" bind:value={q} placeholder={t('ch_placeholder')} aria-label={t('m_chat')} />
	<button class="btn" aria-label={t('m_chat')}>➤</button>
</form>

<style>
	.bar {
		display: flex;
		gap: 8px;
		padding: 10px;
	}
</style>
