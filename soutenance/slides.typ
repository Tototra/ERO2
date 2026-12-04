// Support de soutenance (≤ 15 min, 14 diapositives) — `make slides`
// Schéma du CM : Données → Modélisation/validation → Simulation → Analyse → Préconisations
#set page(paper: "presentation-16-9", margin: (x: 1.4cm, top: 1.5cm, bottom: 1.1cm),
  footer: context [#set text(8pt, fill: gray); SAÉ ERO2 — la moulinette comme système d'attente #h(1fr) #counter(page).display() / 14])
#set text(font: "Helvetica Neue", size: 15pt, lang: "fr")
#show heading.where(level: 1): it => block(below: 0.6em)[#text(23pt, weight: "bold", fill: rgb("#1d3f8f"), it.body)]
#let fig(p, w: 100%) = image("/rapport/figures/" + p, width: w)
#let step(s) = text(10pt, fill: rgb("#e0663a"), weight: "bold", upper(s))
#let key(body) = block(fill: rgb("#eef3fc"), inset: 9pt, radius: 4pt, width: 100%, text(13pt, body))

// 1
#align(center + horizon)[
  #text(30pt, weight: "bold", fill: rgb("#1d3f8f"))[La moulinette comme système d'attente]
  #v(0.3em)
  #text(17pt)[Simulation, validation théorique, benchmark statistique et préconisations]
  #v(1.2em)
  #text(13pt, fill: gray)[SAÉ ERO2 — ING3 SCIA — 2026–2027]
]
#pagebreak()

// 2
#step[Contexte] = Combien de runners, quelles files, quelle politique ?
#grid(columns: (1fr, 1fr), gutter: 1.2cm,
[
- Tag réservé → exécution sur K runners → résultat envoyé au front (1 serveur)
- *Étudiants* : retour rapide, sans refus ni page blanche
- *Pédagogie* : retours avant deadline, équité ING/PREPA
- *Infra* : coût (runners, front, buffers, stockage), pas de calcul gaspillé
],
[
#key[*Règle de l'étude* : aucune conclusion sur une seule simulation. Chaque chiffre est une moyenne sur B = 200 réplications avec IC 95 %, et chaque comparaison est appariée (CRN) avec un d de Cohen.]
])
#pagebreak()

// 3
#step[Données] = Enquête de terrain et hypothèses explicites
#grid(columns: (1.1fr, 1fr), gutter: 1cm,
[
#set text(12.5pt)
#table(columns: 3, stroke: 0.4pt + gray, inset: 5pt,
  [*Id*], [*Hypothèse*], [*Source*],
  [H2], [Poisson, λ = 6 tags/min (3 M/an)], [ordre de grandeur],
  [H3], [K = 16, test-suite 2 min, Exp], [interview],
  [H5], [front : 1 serveur, 7,5 s], [ordre de grandeur],
  [H11], [ING 5/min × 1 min ; PREPA 0,5/min × 7 min], [enquête],
  [H14], [gênant 5 min, inacceptable 15 min], [enquête Q7–Q8],
  [H15], [re-tag p = 0,5 après 10 min], [enquête Q9],
)
],
[
- Questionnaire de 15 questions + interview des assistants
- `make enquete` → `parametres_terrain.yaml` → toutes les campagnes
- *Aucune réponse inventée* : en attendant, les valeurs sont marquées `HYPOTHESE` et soumises à une analyse de sensibilité
- 19 hypothèses tracées (`hypotheses.md`)
])
#pagebreak()

// 4
#step[Modélisation / validation] = Un simulateur, validé contre la théorie
#grid(columns: (1fr, 1fr), gutter: 0.8cm,
[
#set text(13pt)
- Événements discrets (heapq), CRN par flux
- 45 comparaisons simulation/théorie : *44 IC 95 % contiennent la valeur exacte* (≈ 95 % attendu)
- Erlang C, M/M/c/K, Erlang B, Jackson (quantiles), *CTMC exacte du tandem fini*, P-K, Cobham
- La validation a trouvé un bug… dans la *formule* de référence du p99
],
[#fig("cm_exemple_mm1_mm2.png")
#text(11pt)[L'exemple du CM : 40 % des runs isolés concluent à tort ; l'IC apparié tranche.]])
#pagebreak()

// 5
#step[Simulation — cas 1 Q1] = Le goulot est le front, pas les runners
#fig("case1_q1_goulot.png")
#key[Stable si et seulement si λ < Kμ_s et λ < μ_f. À λ = 7, E[T] plafonne à 3,0 min dès K ≈ 24 (plancher fixé par le front) : au-delà, seul un front plus rapide aide (μ_f 8 → 16 : −0,9 min). Pour ρ ≥ 1, N(t) croît linéairement : c'est hors du périmètre de validité.]
#pagebreak()

// 6
#step[Simulation — cas 1 Q2] = Les files finies : refus et pages blanches
#fig("case1_q2_heatmaps_buffers.png", w: 95%)
#text(13pt)[En pointe avec (k_s, k_f) = (10, 5) : *3,7 % de refus, 9,7 % de pages blanches*, 9 % du calcul gaspillé. Pour P_err ≤ 1 % et P_blank ≤ 0,1 % : *k_s ≥ 26, k_f ≥ 53* (CTMC exacte + simulation).]
#pagebreak()

// 7
#step[Simulation — cas 1 Q3] = Le back-up remplace la perte par du délai
#grid(columns: (1.5fr, 1fr), gutter: 0.6cm,
[#fig("case1_q3_vs_p.png")],
[#set text(12.5pt)
- Systématique : *P_blank = 0*, mais E[T] +0,8 min (d = 7), Var +22 % (overflow) à +61 % (retry)
- Aléatoire : P_blank > (1−p)·P_blank — les sauvés prennent les places
- Problèmes : stockage, résultats obsolètes (P(T>15) ×1,7 à ×5,6), IO, ordre FIFO perdu
- *Le back-up ne crée pas de capacité*
])
#pagebreak()

// 8
#step[Simulation — cas 2 Q1] = Atelier C : le mélange double l'attente
#fig("case2_q1_populations.png")
#key[FIFO : même attente W pour tous, mais C_s² = 3,5 *double* l'attente (+0,52 min, IC de Welch [0,48 ; 0,57]). Les ING attendent 2,5 fois leur temps de service, les PREPA 1,2 fois.]
#pagebreak()

// 9
#step[Analyse — cas 2 Q2] = Le barrage t_b / t_b/2 : rejeté
#fig("case2_q2_barrage.png")
#text(13pt)[*Perte* : 2/3 des tags ING refusés. *Rétention* : séjour ING ×10 à t_b = 30 (d = 57), rafale à l'ouverture qui ralentit aussi les PREPA (+7 min). Toutes les différences appariées sont significatives.]
#pagebreak()

// 10
#step[Analyse — proposition] = Priorité aux jobs courts, avec vieillissement
#grid(columns: (1.6fr, 1fr), gutter: 0.5cm,
[#fig("case2_proposal.png")],
[#set text(12.5pt)
- Candidats : priorités, vieillissement Δ, round-robin, serveurs dédiés, SJF (borne), +1/+2 serveurs
- 5 critères, seuils, front de Pareto, scores par acteur, 20 000 jeux de poids
- Budget constant : priorité ING, E[T] par tag *−17 %*
- *Le classement dépend de la définition de l'équité* (relative ou absolue)
- Serveurs dédiés : perte de mutualisation
])
#pagebreak()

// 11
#step[Analyse — robustesse] = Scénarios terrain : rush, croissance, pointe
#fig("robustesse_rush.png")
#text(13pt)[La configuration actuelle « paraît » rapide pendant le rush parce qu'elle *perd 11 %* des résultats. En pointe Atelier C (ρ = 0,95), la priorité stricte affame les PREPA (+60 %) ; vieillissement + 1 serveur tient (2,4 / 9,6 min).]
#pagebreak()

// 12
#step[Analyse — facteur humain] = Le re-tag des impatients : effondrement
#grid(columns: (1fr, 1fr), gutter: 1cm,
[
#set text(14pt)
- Re-tag avec p = 0,5 après 10 min d'attente :
  - λ = 6 : +0,5 % de charge, sans effet
  - *λ = 7,5 : E[T] passe de 5,5 à 576 min*
- Boucle de rétroaction → régime saturé *métastable*
- C'est le facteur externe au plus fort impact de l'étude
],
[#key[*Parade gratuite* : dédoublonner les tags (un nouveau tag remplace celui déjà en file), afficher la position dans la file et une estimation d'attente, quota par étudiant.]])
#pagebreak()

// 13
#step[Préconisations] = Recommandations chiffrées
#set text(12pt)
#table(columns: (auto, 1fr, 1fr, 1fr), stroke: 0.4pt + gray, inset: 5pt,
  [*\#*], [*Recommandation*], [*Gain simulé*], [*Risque / validité*],
  [R1], [Front d'abord : ρ2 ≤ 0,8 en pointe (front ×1,5)], [E[T] pointe 4,6 → 3,1 min ; absorbe ×1,5], [coût du front],
  [R2], [k_s ≥ 26 (K=16), k_f ≥ 53], [P_blank 9,7 % → 0,1 %], [valable si ρ2 ≤ 0,94],
  [R3], [Back-up overflow systématique, stockage ≥ 50], [P_blank = 0], [alerte si λ ≥ μ_f],
  [R4], [Atelier C : priorité ING + vieillissement Δ ≈ 5–10 min (+1 serveur)], [ING −17 à −24 % ; K=11 : ING −36 %, PREPA −4 %], [Δ trop grand ⇒ famine PREPA],
  [R5], [Pas de barrage t_b / t_b/2], [évite 2/3 de refus ou séjour ×10], [—],
  [R6], [Dédoublonner les tags], [supprime l'effondrement], [identifier étudiant/exercice],
  [R7], [Effectifs ×2 : K = 32, front ×2], [p90 28 → 4,9 min], [revalider durées],
)
#pagebreak()

// 14
#set text(15pt)
#step[Limites et suite] = Périmètre de validité et auto-positionnement
#grid(columns: (1fr, 1fr), gutter: 1cm,
[
*Limites*
- Paramètres non encore calibrés sur le terrain (sensibilité testée)
- Moyennes valables seulement si ρ < 1 ; relaxation lente près de 1
- Arrivées groupées non modélisées ; front = 1 serveur accéléré
- Équité : choix de valeurs laissé à la pédagogie
],
[
*Auto-positionnement*
- C1 : métriques par acteur, journal V0 → V7, R1 à R7 chiffrées
- C2 : benchmark versionné, 45 comparaisons à la théorie, statistiques complètes
- C3 : scénarios S1 à S4, facteur humain ; *à finaliser avec les vraies réponses*
#v(0.6em)
#text(12pt, fill: gray)[Tout est régénérable : `make all`]
])
