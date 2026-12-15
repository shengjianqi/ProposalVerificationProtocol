# The minimal structure of scientific discovery by AI agents

Jianqi Sheng · Department of Physics, City University of Hong Kong

**Working paper · 15 December 2026** · Independent review is pending.

[Read the 14-page paper](main.pdf) · [Download the single LaTeX source](main.tex) · [View the three figures](../docs/figures.pdf)

The sender commits a message before the receiver learns which spectral window to test. Figure 1 specifies the access rules. Figure 2 shows two records giving identical current verdicts but opposite answers after the same new comparison. Figure 3 compares the message lengths and the cost of repeated handoffs.

The results concern a deterministic, zero-error model of synthetic spectra. The agent experiment in Section 7 is a proposed test. The 217–239 bit interval at 601 joins is a pair of proven bounds, with public code and raw storage excluded.

## Build the manuscript

Run the following commands from the repository root in a POSIX shell with pdfLaTeX, New TX fonts, Helvetica and TikZ installed. All figures, references and certificate weights are in `main.tex`. The figure PDF is optional.

```sh
mkdir -p paper-build
for pass in 1 2 3; do
  pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=paper-build paper/main.tex || exit 1
done
```

## Verify the finite certificates

Run with the Python standard library and assertions enabled. The [pinned implementation](https://github.com/shengjianqi/ProposalVerificationProtocol/tree/76097ab5b25fa441cbb270d93187da46a79e0321/asdn) is the version cited in the paper.

```sh
python -m asdn.window_bound
python -m asdn.window_rate
python -m asdn.window_239_verify
python -m asdn.persistent_windows
```

The first check establishes the four-bit lower bound at nine joins. The second verifies the 217-bit lower bound and a weaker upper bound. The third verifies the 239-bit upper bound. The last checks the periodic updating schedule. See [the window model](../asdn/MINIMAL.md) and [the update proof](../asdn/PERSISTENCE.md).

## Earlier versions

The [13 December manuscript and source](https://github.com/shengjianqi/ProposalVerificationProtocol/tree/76097ab5b25fa441cbb270d93187da46a79e0321/paper) compare predictions made with and without evidence from another study. The [supplement](supplement.pdf) and [its source](supplement.tex) belong to that version only.

The [12 December manuscript](https://github.com/shengjianqi/ProposalVerificationProtocol/blob/7bb12b01592b99ee9f193f0c53c6a05c34bc7ade/paper/main.pdf), its [source](https://github.com/shengjianqi/ProposalVerificationProtocol/blob/7bb12b01592b99ee9f193f0c53c6a05c34bc7ade/paper/main.tex) and its [reproduction instructions](https://github.com/shengjianqi/ProposalVerificationProtocol/tree/7bb12b01592b99ee9f193f0c53c6a05c34bc7ade/paper) remain available. The [interactive example](https://shengjianqi.github.io/ProposalVerificationProtocol/#five-trials) illustrates that version's five-trial decision problem.

The [Zenodo software archive](https://doi.org/10.5281/zenodo.25128457) contains the earlier decision-theory checks. Its DOI identifies that software snapshot.
