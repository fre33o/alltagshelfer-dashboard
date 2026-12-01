<script lang="ts">
	import type { Snippet } from 'svelte';

	// Bottom sheet (dialog from below). Closes on backdrop tap and Escape.
	let { open = $bindable(false), title, children }: { open: boolean; title: string; children: Snippet } = $props();

	function key(e: KeyboardEvent) {
		if (e.key === 'Escape') open = false;
	}
</script>

<svelte:window onkeydown={key} />

{#if open}
	<div class="backdrop" role="presentation" onclick={() => (open = false)}></div>
	<div class="sheet" role="dialog" aria-modal="true" aria-label={title}>
		<div class="grip" aria-hidden="true"></div>
		<h2>{title}</h2>
		{@render children()}
	</div>
{/if}

<style>
	.backdrop {
		position: fixed;
		inset: 0;
		z-index: 20;
		background: rgba(0, 0, 0, 0.5);
	}
	.sheet {
		position: fixed;
		z-index: 21;
		left: 0;
		right: 0;
		bottom: 0;
		max-height: 90dvh;
		overflow: auto;
		max-width: 720px;
		margin: 0 auto;
		padding: 8px 16px calc(16px + env(safe-area-inset-bottom));
		background: var(--card);
		border-radius: var(--radius) var(--radius) 0 0;
		border: 1px solid var(--border);
		animation: up 0.2s ease-out;
	}
	.grip {
		width: 40px;
		height: 4px;
		border-radius: 2px;
		background: var(--border);
		margin: 4px auto 10px;
	}
	h2 {
		margin: 0 0 12px;
		font-size: 1.15rem;
	}
	@keyframes up {
		from {
			transform: translateY(30px);
			opacity: 0;
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.sheet {
			animation: none;
		}
	}
</style>
