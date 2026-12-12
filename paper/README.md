# The minimal structure of scientific discovery by AI agents

Jianqi Sheng · Department of Physics, City University of Hong Kong

[Interactive example](https://shengjianqi.github.io/ProposalVerificationProtocol/) · [Read the manuscript (PDF)](main.pdf) · [View the LaTeX source](main.tex) · [Reproduce the calculations](https://doi.org/10.5281/zenodo.25128457)

An agent can become confident in one model while overlooking an error shared by every candidate. The paper studies when to spend a limited experimental budget on testing a shared prediction. In one five-trial example, the agent stops comparing models as soon as further observations cannot change its decision. It uses the remaining trials to detect a shared error with probability 157/512 (30.7%) while retaining the best possible classification accuracy.

The paper studies which experiment to run next. [PVP](../README.md) records claims and checks so that others can replay the evidence.

## Build the paper

The single source file contains all sections and 30 references. With a TeX distribution that includes the New TX fonts, run these commands from the repository root to resolve citations and cross-references.

```sh
mkdir paper-build
pdflatex -no-shell-escape -halt-on-error -output-directory=paper-build paper/main.tex
pdflatex -no-shell-escape -halt-on-error -output-directory=paper-build paper/main.tex
pdflatex -no-shell-escape -halt-on-error -output-directory=paper-build paper/main.tex
```

## Verify the numerical examples

Download and extract the [Zenodo software archive](https://doi.org/10.5281/zenodo.25128457). From the extracted directory containing `reproduce.py`, run the following command with Python 3.12 and a fresh output directory.

```sh
python reproduce.py results --checks-only
```

The script compares nine calculations with their reference outputs and writes `results/report.json`. The archive includes an earlier manuscript snapshot. The PDF here includes the archive citation and a statement on the use of generative AI. The DOI identifies the software archive.
