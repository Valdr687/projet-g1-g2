<script>
	// Route: /login (Alias vers /account/login)
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';

	onMount(() => {
		goto('/account/login', { replaceState: true });
	});
</script>

<p>Redirection vers <a href="/account/login">/account/login</a>...</p>

