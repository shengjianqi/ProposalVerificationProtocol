# Minimum information for a scientific handoff

15 December 2026 · Constructed spectra · [Python example](minimal_windows.py) · [Tests](../test_minimal_windows.py)

An investigator records a spectrum, sends a single message and leaves. A successor
then selects a frequency window. How short can the message be if the successor
must always answer correctly whether the recorded spectrum has a single peak
in that window?

## A collision between two histories

Each pair of columns represents two points in order of increasing frequency.
Within a pair the second value is twice the first. A single peak allows ties
and includes a peak at either endpoint.

| Record | Pair 1 | Pair 2 | Pair 3 | Whole spectrum | First two pairs |
| --- | --- | --- | --- | --- | --- |
| A | 1, 2 | 1, 2 | 2, 4 | No | No |
| B | 1, 2 | 2, 4 | 2, 4 | No | Yes |

Both histories have the same within-pair shares (2/3 everywhere) and the same
whole-spectrum verdict. A successor who inherits just those facts cannot
answer the last column reliably. The two histories require different answers
to the same question.

## What the message must preserve

Fix the number of pairs, the allowed questions and the decoder before transmission.
Both parties know the family of positive pairs $(s_i,2s_i)$. Only the sender
knows the scales. The successor cannot consult the archive, request a measurement
or use another channel. For a fixed window width, the start is revealed only
after the message has been fixed. Require zero error and a fixed message length.

For ten pairs the exact cost depends on the allowed follow-up.

| Question | Distinct answer vectors | Minimum bits |
| --- | ---: | ---: |
| Does *some* single-peaked spectrum have these shares? | 1 | 0 |
| Is the *recorded* spectrum single-peaked overall? | 2 | 1 |
| Is the recorded spectrum single-peaked in a chosen three-pair window? | 114 | 7 |
| Is it single-peaked in a chosen two-pair window? | 512 | 9 |

The first question always admits a witness. Choose each successive scale to
be twice the previous scale. Adjacent pairs meet at the same height.
The remaining questions concern what actually happened in a particular record.

## Why the bounds are exact

1. **Reduce the spectrum to joins.** Write a 1 at join $i$ if $s_{i+1}<2s_i$,
   otherwise write a 0. Every pair rises strictly. A drop at a join must
   therefore be followed by a rise, ruling out a single peak in any window
   containing that join. Without drops the window is nondecreasing.
2. **Realize every pattern.** Start at scale 1. Keep the scale unchanged for
   a 1 and double it for a 0. This realizes every binary string of length
   $n-1$ using positive integers. Enumerating the strings covers all possible
   answers, even for arbitrary positive real scales.
3. **Count distinguishable records.** For each string, list the answers for
   all allowed starts in order. If two vectors differ, at least one question
   distinguishes them. Sending the same message for both would force the
   decoder to give an incorrect answer for one record. Thus $M$ distinct
   vectors require at least $M$ messages. Numbering the vectors in a public
   sorted table attains the bound of $\lceil\log_2 M\rceil$ bits.

For two-pair windows each answer reveals one join, so all $2^{n-1}$ patterns
remain distinct. For three-pair windows each answer depends on two overlapping
joins. With ten pairs, enumeration reduces the 512 patterns to 114 distinct
vectors. Six bits encode only 64 messages. Seven encode 128.

## Reproduce the handoff

Run from the repository root with Python 3.9 or newer and the standard library.

```sh
python -m asdn.minimal_windows
python -m unittest -v test_minimal_windows
```

The program checks 1,022 join patterns across two through ten pairs. It
compares the join rule against a direct search over peak locations for every
window and builds a table for each width. It then transmits the index of one
answer vector for ten pairs and a width of three. The last three lines are

```text
width 3 message 1010010
zero-based start 0 single peak True
zero-based start 1 single peak False
```

The seven bits count only the record-dependent message. The public table
costs memory and the demonstration enumerates exponentially many patterns.
No source records need to be deleted. Keep raw evidence and provenance for audit.

## What remains open in this project

The [earlier handoffs](SUSTAINED.md) motivate this question. The counts above
come from an exact finite calculation. They do not measure agent performance,
physical prevalence or a universal minimum for discovery.

The next step is to count attainable answer vectors for general widths without
enumerating all spectra. Then allow one new measurement and ask which distinctions
the successor can recover. A separate agent test must check whether a successor
can actually use a sufficient message. An agent's mistake alone cannot establish
that the message lacks information.
