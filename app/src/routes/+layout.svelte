<script>
	import Navigation from '$lib/navigation.svelte';

	let { children } = $props();
</script>

<div class="app-layout">
	<Navigation />
	<main class="main-content">
		{@render children()}
	</main>
</div>

<style>
	:global(body) {
		margin: 0;
		padding: 0;
		font-family: system-ui, -apple-system, sans-serif;
	}

	.app-layout {
		display: flex;
		min-height: 100vh;
	}

	.main-content {
		flex: 1;
		padding: 2rem;
		overflow-y: auto;
	}
</style>

