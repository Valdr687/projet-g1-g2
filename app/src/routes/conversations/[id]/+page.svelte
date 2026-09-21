<script>
	// Route: /conversations/[id]
	import { page } from '$app/state';
</script>

<svelte:head>
	<title>Conversation {page.params.id} | Vauban AI</title>
</svelte:head>

<section class="page-conversation-detail">
	<h1>Conversation #{page.params.id}</h1>
	<p>Affichage des messages de la conversation sélectionnée.</p>
</section>

