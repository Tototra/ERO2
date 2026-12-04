# SAÉ ERO2 — Simulation de la moulinette EPITA (systèmes d'attente)

Projet de groupe du cours ERO2 (ING3, 2026–2027). Les consignes pour Claude Code sont dans `CLAUDE.md`, la feuille de route dans `PLAN.md`, et les sources du cours dans `docs/`.

## Livrables
- `rapport/rapport.pdf` : le rapport (source Typst `rapport/rapport.typ`, généré depuis `rapport/rapport.src.md` avec les tableaux des campagnes).
- `rapport/hypotheses.md`, `metriques.md`, `iterations.md`, `autopositionnement.md`.
- `soutenance/slides.pdf` (source `slides.typ`), `notes_orales.md`, `fiche_comprehension.md` (formules et Q/R du jury).
- `results/<campagne>/<date>_<githash>/` : le benchmark versionné (config, raw.parquet, summary.csv, figures).

## Reproduire
```bash
make setup        # venv uv + dépendances (pandoc embarqué via pypandoc_binary ; typst requis)
make test         # 40 tests
make all          # validate, case1, case2, robustness, report, slides
```

## À faire de votre côté (Claude Code ne peut pas le faire seul)
1. **Diffuser l'enquête** (`docs/ENQUETE_TERRAIN.md`) et interviewer un assistant. Déposer l'export anonymisé dans `data/enquete/reponses.csv`, puis lancer `make enquete && make all`. Les paramètres de terrain remplacent alors les hypothèses, et le rapport se met à jour. Sans cela, le critère 3 plafonne à environ 4/6.
2. Télécharger les PDF du cours dans `docs/pdf/` pour une relecture croisée.
3. Confirmer les dates de rendu et de soutenance auprès de N. Karamanov.
4. Réserver le coaching avant le 18/12, avec `rapport/autopositionnement.md`.
