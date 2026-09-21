<aside class="sidebar">
	<div class="logo">
		<a href="/">Vauban AI</a>
	</div>

	<nav class="nav-links">
		<a href="/" title="Nouvelle recherche / Chat">Accueil (Chat)</a>
		<a href="/conversations" title="Historique">Historique</a>
		<a href="/documents" title="Documents">Documents</a>
		<a href="/account" title="Profil & Consommation">Mon Compte</a>
		<a href="/admin" title="Administration">Administration</a>
	</nav>

	<div class="nav-auth">
		<a href="/account/login">Connexion</a>
	</div>
</aside>

<style>
	.sidebar {
		display: flex;
		flex-direction: column;
		width: 220px;
		height: 100vh;
		padding: 1rem;
		border-right: 1px solid #333;
	}

	.nav-links {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
		margin-top: 2rem;
		flex: 1;
	}

	.nav-auth {
		margin-top: auto;
	}
</style>

