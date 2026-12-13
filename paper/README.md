# The minimal structure of scientific discovery by AI agents

Jianqi Sheng · Department of Physics, City University of Hong Kong

**Working paper · 13 December 2026** · Independent review is pending.

| Document | Read | Self-contained LaTeX |
| --- | --- | --- |
| Main text, 15 pages | [PDF](main.pdf) | [main.tex](main.tex) |
| Supplementary analysis, 9 pages | [PDF](supplement.pdf) | [supplement.tex](supplement.tex) |

## What changed

This revision asks how much evidence from another study can improve a prediction. In an optical replay both selection rules chose linear interpolation. In a second replay a language model revised forecasts for two of 46 eclipsing binaries. The locked choices limited the possible mean gain in capped timing loss to less than 0.352 seconds. That bound ruled out the specified one-minute improvement before later light curves were examined. It does not establish the direction of the gain.

The paper also compares prediction and testing strategies on simulated signals. The supplement gives derivations, sensitivity checks and the scope of the timing bound. [PVP](../README.md) records proposals and checks. The manuscript studies what can be inferred from the decisions and measurements.

## Build both documents

Use pdfLaTeX with New TX fonts, TikZ, natbib, xurl and the other packages listed in each preamble. Run from the repository root in a POSIX shell. Each file includes its figures and references.

```sh
mkdir -p paper-build
for document in main supplement; do
  for pass in 1 2 3; do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=paper-build "paper/$document.tex" || exit 1
  done
done
```

## Versions and research materials

The [12 December manuscript](https://github.com/shengjianqi/ProposalVerificationProtocol/blob/7bb12b01592b99ee9f193f0c53c6a05c34bc7ade/paper/main.pdf), its [source](https://github.com/shengjianqi/ProposalVerificationProtocol/blob/7bb12b01592b99ee9f193f0c53c6a05c34bc7ade/paper/main.tex) and its [reproduction instructions](https://github.com/shengjianqi/ProposalVerificationProtocol/tree/7bb12b01592b99ee9f193f0c53c6a05c34bc7ade/paper) remain available. The [interactive example](https://shengjianqi.github.io/ProposalVerificationProtocol/#five-trials) illustrates that version's five-trial decision problem.

The [Zenodo software archive](https://doi.org/10.5281/zenodo.25128457) contains an earlier snapshot and nine decision-theory checks. The DOI identifies the software archive. The current PDF and LaTeX files can be read and built independently. The new analysis code and derived data have yet to be deposited. See the data and code availability sections of the main text for details.
