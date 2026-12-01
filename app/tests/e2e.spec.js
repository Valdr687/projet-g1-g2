import { test, expect } from '@playwright/test'

test.describe('Vauban AI — parcours complet et boutons', () => {
  test('inscription, recherche avec filtres et pièce jointe, rapport, favoris, aide, historique et profil', async ({ page }) => {
    const username = `e2e_${Date.now()}`

    // 1. Redirection vers la connexion puis inscription
    await page.goto('/')
    await expect(page).toHaveURL(/#\/connexion/)

    await page.getByRole('link', { name: 'Créer un compte' }).click()
    await expect(page).toHaveURL(/#\/inscription/)

    await page.getByLabel('Prénom').fill('Alice')
    await page.getByLabel('Nom', { exact: true }).fill('Martin')
    await page.getByLabel("Nom d'utilisateur").fill(username)
    await page.getByLabel('Email').fill(`${username}@example.org`)
    await page.getByLabel('Mot de passe').fill('motdepasse123')
    await page.getByRole('button', { name: 'Créer mon compte' }).click()

    // Connectée et redirigée vers l'accueil
    await expect(page.getByText('Quelles entreprises cherchez-vous ?')).toBeVisible()

    // 2. Bouton Filtres : ouvrir, saisir, compter, réinitialiser, puis remplir
    const btnFiltres = page.getByRole('button', { name: /Filtres/ })
    await btnFiltres.click()
    await page.getByLabel('Localisation').fill('Lille')
    await page.getByLabel('Secteur / NAF').fill('Droit')
    await expect(btnFiltres).toContainText('Filtres (2)')

    await page.getByRole('button', { name: 'Réinitialiser les filtres' }).click()
    await expect(btnFiltres).toHaveText('Filtres')
    await page.getByLabel('Localisation').fill('Lille')

    // 3. Bouton Joindre : téléverser un fichier, vérifier la puce, retirer, puis re-joindre
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles({
      name: 'brief.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from('Contexte client'),
    })
    await expect(page.locator('.attachment-chip')).toContainText('brief.txt')
    await page.locator('.attachment-remove').click()
    await expect(page.locator('.attachment-chip')).toHaveCount(0)

    await fileInput.setInputFiles({
      name: 'cahier.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from('Cahier des charges'),
    })
    await expect(page.locator('.attachment-chip')).toContainText('cahier.txt')

    // 4. Lancer la recherche -> chargement SSE -> rapport
    await page.locator('.search-input').fill("Cabinets d'avocats d'affaires")
    await page.getByRole('button', { name: 'Rechercher' }).click()

    await expect(page).toHaveURL(/#\/rapport\//, { timeout: 15_000 })
    await expect(page.getByText('Synthèse Vauban AI')).toBeVisible()
    await expect(page.locator('article.card')).toHaveCount(3)

    // 5. Bouton Trier : Pertinence ↓ -> Pertinence ↑ -> Nom A–Z
    const cardTitles = page.locator('article.card .card-title')
    await expect(cardTitles.first()).toHaveText('Delsol Avocats')

    await page.getByRole('button', { name: 'Pertinence ↓' }).click()
    await expect(page.getByRole('button', { name: 'Pertinence ↑' })).toBeVisible()
    await expect(cardTitles.first()).toHaveText('Fidal – Bureau de Lille')

    await page.getByRole('button', { name: 'Pertinence ↑' }).click()
    await expect(page.getByRole('button', { name: 'Nom A–Z' })).toBeVisible()
    await expect(cardTitles.first()).toHaveText('Cabinet Verley & Associés')

    // 6. Bouton Vue : basculer Liste <-> Grille
    await page.getByRole('button', { name: 'Grille' }).click()
    await expect(page.locator('.results-grid')).toBeVisible()
    await page.getByRole('button', { name: 'Liste' }).click()
    await expect(page.locator('.results-grid')).toHaveCount(0)

    // 7. Bouton Exporter : téléchargement d'un fichier Markdown
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('button', { name: 'Exporter' }).click(),
    ])
    expect(download.suggestedFilename()).toMatch(/^vauban-.*\.md$/)

    // 8. Bouton Partager : copie du lien
    await page.getByRole('button', { name: 'Partager' }).click()
    await expect(page.getByRole('button', { name: 'Lien copié' })).toBeVisible()

    // 9. Bouton Sauvegarder (favori) + page Favoris
    const firstBookmark = page.locator('article.card').first().getByRole('button', { name: 'Sauvegarder' })
    await firstBookmark.click()
    await expect(page.locator('article.card').first().getByRole('button', { name: 'Retirer des favoris' })).toBeVisible()

    await page.getByRole('button', { name: 'Favoris', exact: true }).click()
    await expect(page).toHaveURL(/#\/favoris/)
    await expect(page.locator('article.card')).toHaveCount(1)
    await expect(page.locator('article.card .card-title')).toHaveText('Cabinet Verley & Associés')

    // Retirer le favori depuis la page Favoris
    await page.getByRole('button', { name: 'Retirer des favoris' }).click()
    await expect(page.getByText("Aucune entreprise sauvegardée pour l'instant.")).toBeVisible()

    // 10. Bouton Aide
    await page.getByRole('button', { name: 'Aide' }).click()
    await expect(page).toHaveURL(/#\/aide/)
    await expect(page.getByText("Guide d'utilisation")).toBeVisible()

    // 11. Historique + Affiner depuis le rapport
    await page.getByRole('button', { name: 'Historique' }).click()
    await expect(page).toHaveURL(/#\/historique/)
    await expect(page.locator('.history-item')).toHaveCount(1)
    await page.locator('.history-item').first().click()
    await expect(page).toHaveURL(/#\/rapport\//)

    await page.getByRole('button', { name: 'Affiner' }).click()
    await expect(page).toHaveURL(/#\/\?q=/)
    await expect(page.locator('.search-input')).toHaveValue(/Cabinets d'avocats/)

    // 12. Profil : quota + changement de mot de passe
    await page.getByRole('button', { name: 'Mon profil' }).click()
    await expect(page).toHaveURL(/#\/profil/)
    await expect(page.getByText('Quota de recherches')).toBeVisible()

    await page.getByLabel('Mot de passe actuel').fill('motdepasse123')
    await page.getByLabel('Nouveau mot de passe', { exact: true }).fill('nouveaumdp456')
    await page.getByLabel('Confirmer le nouveau mot de passe').fill('nouveaumdp456')
    await page.getByRole('button', { name: 'Changer le mot de passe' }).click()
    await expect(page.getByText('Mot de passe modifié.')).toBeVisible()
  })
})
