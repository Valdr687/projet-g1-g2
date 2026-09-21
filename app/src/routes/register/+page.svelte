<script>
	// Route: /register (Alias vers /account/register)
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';

	onMount(() => {
		goto('/account/register', { replaceState: true });
	});
</script>

<p>Redirection vers <a href="/account/register">/account/register</a>...</p>

