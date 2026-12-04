"""Construit rapport/rapport.md à partir de rapport/rapport.src.md.

Chaque marqueur `<!-- table: nom | col1, col2, ... | fmt -->` est remplacé par le tableau
rapport/tables/nom.csv (colonnes choisies, format numérique optionnel, défaut .3g) : les tableaux du
rapport sont donc toujours ceux de la dernière campagne (`make <campagne>` puis `make report`).
"""
from __future__ import annotations

import re

import pandas as pd

from .experiment import ROOT

SRC = ROOT / "rapport" / "rapport.src.md"
OUT = ROOT / "rapport" / "rapport.md"
TABLES = ROOT / "rapport" / "tables"
MARK = re.compile(r"<!--\s*table:\s*([\w\-]+)\s*(?:\|\s*([^|]*?)\s*)?(?:\|\s*(\S+)\s*)?-->")


def render(m: re.Match) -> str:
    name, cols, fmt = m.group(1), m.group(2), m.group(3) or ".3g"
    if cols and re.fullmatch(r"\.\d+[a-z]", cols):  # `<!-- table: nom | .4g -->` : format seul
        cols, fmt = None, cols
    df = pd.read_csv(TABLES / f"{name}.csv")
    if cols:
        df = df[[c.strip() for c in cols.split(",")]]
    df.columns = [str(c).replace("|", "—") for c in df.columns]  # « | » casserait le tableau Markdown
    for c in df.columns:
        if df[c].dtype == bool:
            df[c] = df[c].map({True: "oui", False: "non"})
    return df.to_markdown(index=False, floatfmt=fmt)


def main() -> None:
    text = MARK.sub(render, SRC.read_text())
    OUT.write_text("<!-- Fichier GÉNÉRÉ par `make report` depuis rapport.src.md : ne pas éditer -->\n\n" + text)
    print(f"{OUT.relative_to(ROOT)} généré")


if __name__ == "__main__":
    main()
