# Documents LaTeX de Trust-Lens

Sources LaTeX et PDF compilés des trois livrables du projet.

| Dossier | Livrable | Fichier |
| --- | --- | --- |
| `rapport/` | Rapport de projet (36 p.) | `rapport/rapport.pdf` |
| `article/` | Article scientifique 2 colonnes (5 p.) | `article/article.pdf` |
| `presentation/` | Support de soutenance Beamer (14 diapositives) | `presentation/presentation.pdf` |

Les ressources communes (logos de l'université et de la FST, captures d'écran de
l'application, bibliographie) sont dans `commun/`.

## Compilation

```bash
cd docs/latex/rapport      && pdflatex rapport.tex && bibtex rapport \
                           && pdflatex rapport.tex && pdflatex rapport.tex
cd docs/latex/article      && pdflatex article.tex && pdflatex article.tex
cd docs/latex/presentation && pdflatex presentation.tex && pdflatex presentation.tex
```

Paquets TeX Live nécessaires (au-delà du schéma de base) :

```
beamer tcolorbox booktabs enumitem titlesec caption float setspace tocloft multirow
siunitx pgfplots fira tex-gyre fontaxes babel-french xurl makecell adjustbox ltablex
xltabular pdfpages transparent lastpage needspace ragged2e csquotes microtype
fancyhdr psnfss url hyphen-french rsfs
```

Avec une installation minimale, `tlmgr install` accepte cette liste telle quelle.
