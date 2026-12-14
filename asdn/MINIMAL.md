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

## When to consult the archive

Keep ten pairs and a width of three. The sender leaves a fixed-length message.
An eleventh pair arrives. Everyone learns only whether the new join drops.
The successor must answer **one** question about any of the nine windows.
A lookup returns one of the nine original drop bits, including positions outside
the window. The archive remains intact. We charge only the message and specify
the lookup budget separately.

| Access to the archive | Minimum bits | What one optimal sender transmits |
| --- | ---: | --- |
| None | 8 | Index of the old answers and the final old drop bit jointly |
| At most one lookup before learning the start | 7 | Index of the old answers |
| At most one lookup after learning the start | 4 | Drop bits at positions 1, 3, 5 and 7, counting from zero |

**Why an update costs information.** The two old drop strings `10` and `11`
both fail their only three-pair test. Append a zero to each and the new
windows give opposite answers. For ten pairs, combining the old vector and the
last drop gives 151 possibilities. A new zero exposes all 151 distinct vectors
of answers. A new one makes the last answer negative regardless of history.
Thus 151 messages suffice and 128 fail. This is the usual distinct-row count
for [deterministic one-way communication](https://arxiv.org/pdf/1604.05663#page=3).

**Early lookup.** For a fixed incoming zero the message determines whether and
where to read. The response creates at most two branches per message. Six
bits therefore distinguish at most 128 vectors. Seven suffice to encode the
114 old vectors. Read the last old bit if the new join does not drop.

**Late lookup.** Each old window uses two consecutive joins. One is in the
message. If it drops, the answer is negative. Otherwise read the other join.
For the new window the public bit takes the place of the stored bit.

To exclude every three-bit scheme, fix the incoming bit to zero and ask only
old questions. For a fixed message and start, every possible answer function
is constant, a raw bit or its complement. That gives 20 possibilities.
The [integer certificate](window_bound.py) weights the 512 histories by a
total of 1,079. It intersects the sets correctly answered at successive starts,
discarding intersections too small ever to exceed 132. No policy for one
message covers more than 132 units. Eight messages cover at most 1,056.
This proves a four-bit minimum even if different histories with identical
old answers receive different messages. It leaves the exact minimum number
of messages between 9 and 16 inclusive.

## Can a longer record beat one bit per two joins?

Yes. With 47 old joins the alternating scheme sends 23 bits. A
[block encoder](window_blocks.py) sends **22 bits** for the same late lookup
budget. The optimum for 47 joins remains open.

Split the old joins into groups of seven with a single verbatim join between
groups. Each group has six internal questions. A row below prescribes one
action per question. B reports a drop somewhere in the window. L and R read
the left or right join and report its drop indicator. A window passes exactly
when the reported indicator is zero.

```text
BLRBLR  BLRLRB  LRBBLR  LRBLRB  RLLRLR  LRLRRL  RBLRRL
```

For each of the 128 group histories at least one row gets all six questions
right. The sender selects the first such row. A question crossing a boundary
has a verbatim join, so only the other endpoint may need a lookup. The
appended join is public. For 47 old joins the six row choices and five
separators give $7^6 2^5 = 3{,}764{,}768$ messages. Number them jointly before
rounding. For arbitrary lengths each full eight joins contribute a factor of
14. A final shorter group costs at most three bits. The achievable limiting
rate is $\log_2(14)/8$ or about 0.476 bits per old join.

## Reproduce the timing comparison

```sh
python -m asdn.window_timing
python -m unittest -v test_window_timing test_window_blocks
```

The timing check covers 512 histories, two updates and nine starts.
Across these 9,216 single-question cases, each lookup scheme uses 4,608
reads. The tests also recompute the certificate by depth-first search and
check all group boundaries on histories of two through sixteen joins.

## Scope

The [earlier handoffs](SUSTAINED.md) motivate this question. The counts above
come from an exact finite calculation. They do not measure agent performance,
physical prevalence or a universal minimum for discovery.

The cost measures information available to an ideal decoder. An agent's
mistake alone cannot establish that the message lacks information. A single
late lookup guarantees one selected answer. Recovering every answer with that
same lookup would impose the early-lookup constraint.
