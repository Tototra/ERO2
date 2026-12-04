PY := .venv/bin/python
CAMP := $(PY) -m moulinette.campaigns

.PHONY: setup test validate case1 case1_q1 case1_q2 case1_q3 case2 case2_q1 case2_q2 case2_proposal \
        robustness enquete report slides all

setup:            ## environnement virtuel + dépendances
	uv venv .venv && uv pip install -e . pypandoc_binary

test:             ## validation théorique + invariants + stats (pytest)
	$(PY) -m pytest

validate:         ## tableau simu vs théorie, exemple du CM, warm-up, nb de réplications
	$(CAMP).validation

case1_q1:
	$(CAMP).case1_q1
case1_q2:
	$(CAMP).case1_q2
case1_q3:
	$(CAMP).case1_q3
case1: case1_q1 case1_q2 case1_q3

case2_q1:
	$(CAMP).case2_q1
case2_q2:
	$(CAMP).case2_q2
case2_proposal:
	$(CAMP).case2_proposal
case2: case2_q1 case2_q2 case2_proposal

robustness:       ## scénarios terrain S1-S4, lois non exponentielles, re-tag
	$(CAMP).robustness

enquete:          ## dépouillement des VRAIES réponses data/enquete/reponses.csv
	$(PY) -m analysis.enquete

report:           ## rapport.src.md -> rapport.md (tableaux injectés) -> rapport.typ (pandoc) -> rapport.pdf (typst)
	$(PY) -m moulinette.report
	$(PY) -c "import pypandoc; pypandoc.convert_file('rapport/rapport.md', 'typst', outputfile='rapport/rapport.typ', extra_args=['--standalone', '--toc', '-V', 'mainfont=Helvetica Neue', '-V', 'papersize=a4', '-V', 'fontsize=10pt'])"
	typst compile --root . rapport/rapport.typ rapport/rapport.pdf

slides:           ## support de soutenance (typst)
	typst compile --root . soutenance/slides.typ soutenance/slides.pdf

all: test validate case1 case2 robustness report slides
