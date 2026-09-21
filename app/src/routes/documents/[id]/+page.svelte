<script>
	// Route: /documents/[id]
	import { page } from '$app/state';
</script>

<svelte:head>
	<title>Document {page.params.id} | Vauban AI</title>
</svelte:head>

<section class="page-document-detail">
	<h1>Document #{page.params.id}</h1>
	<p>Affichage du document, métadonnées et analyse détaillée.</p>
</section>

