// Template MINIMAL utilisé par AnalyseFactice : titres + paragraphes + chiffres clés.
// Le vrai template (charte + toutes les briques) est template.typ (bloc 2).
#let r = json("rapport.json")

#set document(title: r.titre)
#set page(paper: "a4", margin: 2cm)
#set text(lang: "fr", size: 11pt)

#align(center, text(18pt, weight: "bold", r.titre))
#align(center, text(9pt, fill: red, "Rendu FICTIF (AnalyseFactice)"))

#for s in r.sections [
  = #s.titre
  #for b in s.blocs {
    if b.type == "paragraphe" [#b.texte #parbreak()]
    else if b.type == "chiffre_cle" [*#b.valeur* — #b.libelle #parbreak()]
  }
]
