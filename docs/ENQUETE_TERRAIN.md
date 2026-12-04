# Enquête de terrain — obligatoire (critère 3 : 6 points sur 20)

> Le sujet : « Votre travail devra se baser sur une enquête de terrain que vous ne pouvez ignorer
> dans tout travail d'ingénieur. » Grille, critère 3, niveau max : « Qualification de l'impact d'une
> solution, et test contre des scénarios distincts **en s'appuyant sur une étude de terrain ou des
> interviews**. »

## Règle absolue pour Claude Code
**Ne jamais inventer, simuler ni « estimer » des réponses d'enquête.** Claude Code peut : rédiger le questionnaire, préparer le script d'analyse, définir le format CSV attendu, et traiter les vraies réponses une fois fournies dans `data/enquete/`. Tant qu'il n'y a pas de vraies données, les paramètres comportementaux restent des **hypothèses explicites** marquées `HYPOTHESE` dans la config et le rapport, avec une analyse de sensibilité.

## Objectifs de l'enquête → quels paramètres du modèle elle alimente

| Question terrain | Paramètre / usage dans le modèle |
|---|---|
| Combien de tags poussez-vous par exercice / atelier / projet ? Quand (répartition dans le temps, dernière heure avant deadline) ? | λ (taux d'arrivée), profil temporel λ(t), rush deadline |
| Combien de temps attendez-vous habituellement un résultat ? Le pire vécu ? | ordre de grandeur de T observé → validation empirique |
| Au-delà de combien de minutes d'attente l'attente devient-elle gênante / inacceptable ? | **seuils UX** (SLA : p90 du temps de séjour < X min) |
| Que faites-vous quand le résultat tarde ? (attendre, re-taguer, abandonner, coder sans retour) | comportement de re-tentative → augmentation de λ en congestion (rétroaction) |
| Avez-vous déjà eu un message d'erreur de tag refusé ? Un retour vide / page blanche ? Quelle réaction ? | coût UX d'un refus vs d'une page blanche (pondération des métriques) |
| Préférez-vous un retour rapide mais limité, ou complet mais lent ? | niveau d'information de retour, arbitrage temps/qualité |
| Combien de tags max seraient acceptables par heure / au total ? | politiques de quota (rate limiting) |
| Population : ING / PREPA / année / atelier (ex. Atelier C) | séparation des classes du cas 2 |
| (Assistants / équipe moulinette, interview) : nb de workers, durée typique d'une test-suite, incidents passés, contraintes de coût | K, μ_s, μ_f, coûts infra, facteurs organisationnels |

## Questionnaire prêt à l'emploi (Google Forms / Microsoft Forms, ~3 min)

1. Tu es : PREPA 1ʳᵉ année / PREPA 2ᵉ année / ING1 / ING2 / ING3 / autre.
2. Dans quel contexte utilises-tu (ou as-tu utilisé) le plus la moulinette ? Ateliers / TP / Projets.
3. En moyenne, combien de tags pousses-tu pour un même exercice ou rendu ? (1 / 2–3 / 4–10 / > 10)
4. Quand pousses-tu la majorité de tes tags ? (régulièrement / surtout la veille / surtout la dernière heure avant la deadline)
5. Temps d'attente habituel avant d'obtenir un résultat : (< 1 min / 1–5 min / 5–15 min / 15–60 min / > 1 h)
6. Le pire temps d'attente dont tu te souviennes (texte libre ou durée).
7. À partir de combien de temps l'attente devient gênante ? (1 / 5 / 15 / 30 / 60 min)
8. À partir de combien de temps l'attente devient inacceptable ? (idem)
9. Quand le résultat tarde, tu : attends / re-pousses un tag / continues sans retour / abandonnes / demandes à un assistant (choix multiples).
10. As-tu déjà reçu un refus de tag (message d'erreur) ? Jamais / Rarement / Souvent.
11. As-tu déjà reçu un retour vide (« page blanche ») ? Jamais / Rarement / Souvent.
12. Qu'est-ce qui est le plus pénible : refus immédiat avec message clair, ou attente longue mais résultat garanti ? (échelle 1–5)
13. Préférerais-tu : un quota de tags fixe connu à l'avance / des créneaux réservés par groupe / une file prioritaire pour les rendus courts / pas de limite mais une attente variable ?
14. Un retour partiel rapide (ex. 1ʳᵉ moitié des tests en 30 s) t'aiderait-il ? (1–5)
15. Commentaire libre sur la moulinette.

Interview (10–15 min) d'un ou deux assistants / membres de l'équipe pédagogique ou infra si possible : architecture réelle simplifiée, nb de runners, durée moyenne d'une test-suite par type d'activité, pics observés, incidents (saturation, pertes de résultats), politique actuelle de quotas.

## Format attendu des données
- `data/enquete/reponses.csv` : une ligne par répondant, colonnes `q1_population, q2_contexte, …` (export brut du formulaire, anonymisé).
- `data/enquete/interviews.md` : notes d'interview (anonymisées, avec accord).
- Le script `src/analysis/enquete.py` (à écrire par Claude Code) produit : effectifs par population, distributions des tolérances d'attente, profil temporel déclaré des tags, et un fichier `config/parametres_terrain.yaml` qui alimente les scénarios.

## Exploitation dans le rapport
- Tableau « facteur externe → paramètre ou métrique → impact sur chaque solution ».
- Scénarios distincts tirés du terrain : (S1) journée calme, (S2) rush deadline, (S3) Atelier C ING + PREPA, (S4) croissance des effectifs (+50 %, ×2).
- Seuils UX issus de l'enquête (ex. « 80 % des répondants jugent inacceptable > 15 min ») → contraintes de dimensionnement (choisir K, k_s, k_f, politique pour que p90(T) < seuil).
- Limites : taille et biais de l'échantillon (auto-sélection, mémoire déclarative), à mentionner honnêtement.
