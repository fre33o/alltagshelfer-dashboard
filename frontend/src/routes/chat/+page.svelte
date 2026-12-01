<script lang="ts">
	import { page } from '$app/state';
	import { onMount, tick } from 'svelte';
	import { api, ApiError } from '#lib/api';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { t } from '#lib/i18n/index.svelte';
	import { has, session } from '#lib/me.svelte';
	import { Recorder, speak } from '#lib/modules/voice/recorder';

	// Chat with the assistant. The conversation lives only in this page (not stored).
	type Msg = { role: 'user' | 'assistant'; content: string; actions?: string[] };
	let msgs = $state<Msg[]>([]);
	let q = $state('');
	let busy = $state(false);
	let err = $state('');
	let recording = $state(false);
	let list: HTMLDivElement | undefined = $state();
	const rec = new Recorder();
	const voice = $derived(has('voice') && Recorder.supported());

	async function send(text: string) {
		text = text.trim();
		if (!text || busy) return;
		const history = msgs.slice(-10).map(({ role, content }) => ({ role, content }));
		msgs.push({ role: 'user', content: text });
		q = '';
		busy = true;
		err = '';
		await scroll();
		try {
			const r = await api.post<{ reply: string; actions: { tool: string }[] }>('/chat', { message: text, history });
			msgs.push({ role: 'assistant', content: r.reply, actions: r.actions.map((a) => a.tool) });
		} catch (e) {
			err = e instanceof ApiError && e.code === 'no_ai_key' ? t('ch_no_key') : t('error');
		}
		busy = false;
		await scroll();
	}

	async function scroll() {
		await tick();
		list?.lastElementChild?.scrollIntoView({ behavior: 'smooth', block: 'end' });
	}

	async function mic() {
		if (!recording) {
			try {
				await rec.start();
				recording = true;
			} catch {
				err = t('error');
			}
			return;
		}
		recording = false;
		busy = true;
		try {
			const text = await rec.stop();
			busy = false;
			await send(text);
		} catch {
			busy = false;
			err = t('error');
		}
	}

	onMount(() => {
		const first = page.url.searchParams.get('q');
		if (first) send(first);
	});
</script>

<div class="page chat">
	<PageHeader title={t('m_chat')} />
	<div class="msgs" bind:this={list}>
		<div class="msg assistant">{t('ch_hello', { name: session.me?.name ?? '' })}</div>
		{#each msgs as m, i (i)}
			<div class="msg {m.role}">
				{m.content}
				{#if m.actions?.length}<span class="did">✓ {t('ch_did')}</span>{/if}
				{#if m.role === 'assistant' && voice && m.content}
					<button class="speak" onclick={() => speak(m.content)} aria-label={t('ch_speak')}>🔊</button>
				{/if}
			</div>
		{/each}
		{#if busy}<div class="msg assistant muted">…</div>{/if}
	</div>
	{#if err}<p class="error">{err}</p>{/if}
	<form
		class="bar"
		onsubmit={(e) => {
			e.preventDefault();
			send(q);
		}}
	>
		<input class="field" bind:value={q} placeholder={t('ch_placeholder')} disabled={recording} />
		{#if voice}
			<button type="button" class="btn ghost" class:rec={recording} onclick={mic} aria-label={recording ? t('ch_stop') : t('ch_record')}>
				{recording ? '■' : '🎤'}
			</button>
		{/if}
		<button class="btn" disabled={busy || recording} aria-label={t('m_chat')}>➤</button>
	</form>
</div>

<style>
	.msgs {
		display: flex;
		flex-direction: column;
		gap: 8px;
		padding-bottom: 80px;
	}
	.msg {
		max-width: 85%;
		padding: 10px 14px;
		border-radius: 16px;
		white-space: pre-line;
		line-height: 1.4;
	}
	.user {
		align-self: flex-end;
		background: var(--accent);
		color: var(--on-accent);
	}
	.assistant {
		align-self: flex-start;
		background: var(--card);
		border: 1px solid var(--border);
	}
	.did {
		display: block;
		margin-top: 6px;
		font-size: 0.8rem;
		color: var(--ok);
	}
	.speak {
		border: 0;
		background: none;
		cursor: pointer;
		padding: 4px;
	}
	.bar {
		position: fixed;
		left: 0;
		right: 0;
		bottom: 0;
		display: flex;
		gap: 8px;
		max-width: 720px;
		margin: 0 auto;
		padding: 10px 16px calc(10px + env(safe-area-inset-bottom));
		background: var(--bg);
	}
	.rec {
		background: var(--danger);
		color: #fff;
	}
</style>
