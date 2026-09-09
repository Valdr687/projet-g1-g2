<script setup>
import { useRouter } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'

const router = useRouter()

const groupes = [
  {
    titre: "Aujourd'hui",
    recherches: [
      { texte: "Cabinet d'avocat à Lille", resultats: 12, temps: "il y a 4 min" },
      { texte: "Entreprises agro-alimentaires en Corse", resultats: 28, temps: "il y a 1 h" },
      { texte: "PME industrielles < 50 salariés en Occitanie spécialisées aéronautique", resultats: 17, temps: "il y a 3 h" },
    ]
  },
  {
    titre: "Hier",
    recherches: [
      { texte: "Bureaux d'études thermiques en Île-de-France", resultats: 34, temps: "hier · 17:22" },
      { texte: "Startups SaaS B2B ayant levé en 2024", resultats: 9, temps: "hier · 14:08" },
    ]
  }
]
</script>

<template>
  <div class="app-container">
    <BarreLaterale />

    <main class="main-content">
      <header class="topbar">
        <div class="brand">Vauban<span>·AI</span></div>
        <div class="topbar-actions">
          <div style="position: relative;">
            <img src="/icons/search.svg" alt="" style="position: absolute; left: 16px; top: 50%; transform: translateY(-50%); opacity: 0.5; width: 14px; filter: invert(1);" />
            <input
              type="text"
              placeholder="Filtrer l'historique..."
              style="background: var(--bg-2); border: 1px solid var(--border-1); border-radius: 999px; padding: 8px 16px 8px 40px; color: var(--text-1); outline: none; width: 240px; font-size: 13px;"
            />
          </div>
          <button class="btn-ghost">
            <img src="/icons/trash.svg" alt="" /> Tout effacer
          </button>
        </div>
      </header>

      <div class="page-container">
        <header>
          <div class="text-eyebrow">Historique des recherches</div>
          <h1 class="title-large">Vos requêtes passées</h1>
          <div class="meta-info">
            <span class="font-mono">47 recherches · 30 derniers jours</span>
            <span class="meta-dot"></span>
            <span>Aucune donnée conservée côté serveur</span>
          </div>
        </header>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <section v-for="groupe in groupes" :key="groupe.titre" class="history-group">
          <h2 class="history-group-title">{{ groupe.titre }}</h2>
          <div class="history-list">
            <a
              v-for="recherche in groupe.recherches"
              :key="recherche.texte"
              href="#"
              class="history-item"
              @click.prevent="router.push('/rapport')"
            >
              <div class="history-icon"><img src="/icons/search.svg" alt="" /></div>
              <div class="history-text">{{ recherche.texte }}</div>
              <div class="history-count">{{ recherche.resultats }} résultats</div>
              <div class="history-time">{{ recherche.temps }}</div>
            </a>
          </div>
        </section>
      </div>
    </main>
  </div>
</template>
