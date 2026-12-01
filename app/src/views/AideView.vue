<script setup>
import { useRouter } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { instance } from '../etat.js'

const router = useRouter()
</script>

<template>
  <div class="app-container">
    <BarreLaterale />

    <main class="main-content">
      <header class="topbar">
        <Marque />
        <div class="topbar-actions">
          <button class="btn-ghost" @click="router.push('/')">
            <img src="/icons/plus.svg" alt="" /> Nouvelle recherche
          </button>
        </div>
      </header>

      <div class="page-container">
        <header>
          <div class="text-eyebrow">Aide</div>
          <h1 class="title-large">Guide d'utilisation</h1>
          <div class="meta-info">
            <span>{{ instance.nom }}</span>
          </div>
        </header>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <section class="card">
          <h2 class="section-titre">Formuler une recherche</h2>
          <p class="card-desc">
            Décrivez librement les entreprises recherchées : activité, zone géographique, taille,
            spécialités. Vous pouvez préciser vos critères à l'aide du bouton <strong>Filtres</strong>
            et joindre des documents de contexte via <strong>Joindre</strong> (20 Mo maximum par fichier).
          </p>
          <p class="section-aide">
            Appuyez sur <span class="font-mono">Entrée</span> pour lancer la recherche, ou
            <span class="font-mono">Maj + Entrée</span> pour aller à la ligne.
          </p>
        </section>

        <section class="card">
          <h2 class="section-titre">Les 5 étapes de l'analyse</h2>
          <ol class="help-list">
            <li><strong>Analyse de la requête</strong> — extraction des critères et intentions.</li>
            <li><strong>Pré-filtrage structuré</strong> — sélection sur les bases officielles INSEE / SIREN.</li>
            <li><strong>Recherche vectorielle</strong> — appariement sémantique (Qdrant, BGE-M3).</li>
            <li><strong>Re-ranking</strong> — classement des fiches par pertinence.</li>
            <li><strong>Synthèse</strong> — rédaction d'un rapport structuré et sourcé.</li>
          </ol>
        </section>

        <section class="card">
          <h2 class="section-titre">Rapports, favoris et quotas</h2>
          <p class="card-desc">
            Depuis chaque rapport, vous pouvez <strong>Exporter</strong> le document en Markdown,
            <strong>Partager</strong> son lien, <strong>Affiner</strong> la requête,
            <strong>Trier</strong> les résultats, basculer entre la vue <strong>Liste</strong> et
            <strong>Grille</strong>, ou enregistrer des entreprises dans vos <strong>Favoris</strong>.
          </p>
          <p class="section-aide" style="margin-bottom: 0;">
            Consultez votre consommation et gérez votre mot de passe depuis
            <a href="#" style="color: var(--accent);" @click.prevent="router.push('/profil')">Mon profil</a>.
          </p>
        </section>
      </div>
    </main>
  </div>
</template>
