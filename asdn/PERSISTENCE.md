# The cost of keeping a handoff updatable

For the [constructed spectra](MINIMAL.md), a successor can update a message
from the message itself and the next observation. How much extra space buys
this ability if a future question is still unknown?

**Two extra message values suffice at every length. One extra value cannot
suffice at every length.** These are possible values of one transmitted index.
A larger alphabet costs an additional bit only when it crosses a power of two.

| Old joins | Distinct signatures | Minimum values for one handoff | Values in the updating code | Bits in the updating code |
| ---: | ---: | ---: | ---: | ---: |
| 5 | 16 | 8 | 10 | 4 |
| 6 | 28 | 14 | 16 | 4 |
| 7 | 49 | 25 | 26 | 5 |
| 10 | 265 | 133 | 135 | 8 |

The guarantee minimizes the **largest excess** over an unbounded sequence of
lengths. The construction need not minimize the count separately at each length.

## Model and timing

Each pair of adjacent spectral points has intensities $(s_i,2s_i)$ with
$s_i>0$. Let $d_i$ mark a drop from one pair to the next. All binary histories
are realizable by keeping the next scale unchanged on a drop and doubling it
otherwise. A three-pair window has a single peak exactly when both internal
joins are clear. Write 1 for a passing window, so the old answers are
$y_i=1-(d_i\lor d_{i+1})$.

At length $N\ge2$ the history contains $N$ joins. All parties know $N$ and
the code. There are two permitted operations.

1. **Answer.** Given the message and a public new join $b$, the receiver may
   read one raw old join, then learns which old or new window to answer.
   The read address can depend on the message and $b$. No later read is allowed.
2. **Continue.** The updater maps just the message and $b$ to the next message.
   It has no archive access or saved read results. The next receiver has the
   new message and can probe the extended archive under the same rule.

Require deterministic exact answers for every history, every continuation
and every start. A message may depend on the full history, even when two
histories have identical answers. For each length count the distinct values
the protocol uses, excluding public code and the archive itself.

## The one-handoff baseline

The signature $S=(y,v)$ contains the old answers and last drop $v$. On
appending $b$, the new answer is $1-(v\lor b)$ and the new terminal drop is
$b$. Setting $b=0$ exposes all of $S$ to the possible questions. With the
question still hidden, a single read gives at most two transcripts per message.
Thus $A_N$ signatures require at least $\lceil A_N/2\rceil$ messages.

To attain the bound, fix the first $N-2$ answers. Every such prefix permits
one signature with $v=1$. With $v=0$ it permits either one or two signatures,
distinguished by the penultimate drop. Pair a two-signature group by reading
$v$. In two groups of three, pair the two $v=0$ members of the first group
by reading the penultimate drop. Pair the remaining two zeros with the two
ones across the groups by reading $v$. If one triple remains, use a pair
and a singleton. This leaves at most one singleton overall.

## Why one extra value fails

Suppose every length uses at most $\lceil A_N/2\rceil+1$ values. Each message
meets at most two signatures. At length ten there are 265 signatures and
at most 134 messages, leaving just **three** extra incidences between
signatures and messages. A signature spread over two messages uses one.

Consider any shared message at length five. Appending the same bits to its
histories must preserve that collision. In each argument below, after two
bits the histories end in a drop. Append any common three-bit tail. The seam
always fails, and the two internal tail answers and the last bit distinguish
five tail signatures. Each forced split below therefore occurs in five
disjoint copies at length ten, exceeding the available three incidences.

* **Identical answer words cannot share across different terminal drops.**
  Append 01. The two signatures now differ, yet their actual histories
  agree throughout the suffix. The history previously ending in 0, extended
  by 11 instead, also realizes the failure side. Hence no old position can
  distinguish the two entire classes either. At least one class must split.
* **Different words sharing a message must have the same terminal drop.**
  If their drops differ, try both 01 and 11. The side ending in 1 gives
  the same signature in both extensions, paired with two different
  signatures on the other side. It must split.
* **Each word has at most one partner word.** Append 11. This erases the
  terminal distinction, so two partners would again force one signature
  to share with two others.
* **The all-failure word cannot have a partner.** After 11, any original
  coordinate can take either value on the all-failure side. Use all ones
  or a single zero in that prefix. The two colliding histories agree on
  the appended positions. No read separates the whole classes.

At five joins, the two all-failure signatures must therefore be isolated.
The other fourteen signatures have to fit into seven messages, leaving
no splits or singletons. Of four words admitting both terminal values,
three remain. Each must have the same partner for both values, necessarily
another of those three words. An odd number cannot pair off.

## How two extra values suffice

Classify answer words by which last drops they allow.

| Type | Ending | Possible last drop | Child on a pass | Child on a failure |
| --- | --- | --- | --- | --- |
| A | 1 | 0 | A | B |
| B | 10 | 1 | impossible | C |
| C | all others | 0 and 1 | A | C |

A pass forces both joins clear. Immediately after a pass, a failure forces
a drop. After two failures, one can set the penultimate join to a drop
without spoiling either failure, freeing the last join. A single failure
also allows both terminal values. Consequently word counts $(a,b,c)$ start
at $(1,0,1)$ for two joins and advance to $(a+c,a,b+c)$. This gives
$A_N=a+b+2c$ and the counts used above.

Pair two words when they force opposite values at a common archive address.
For each shared terminal value use one message for that pair. Keep any
nonshared signature separate. Every message determines the terminal drop,
so the updater knows which answer to append. Equal-type pairs stay paired
with their original probe position. An A–C pair produces A–A on a pass and
B–C on a failure. A B–C pair produces C–C on failure and releases the
pass child of C as a free word. A previously separate signature can thus
join a pair without any read by the updater.

The finite [schedule and checker](persistent_windows.py) match the remaining
free children. Each row specifies two answer suffixes and a separating join.
The checker enumerates their raw realizations and checks the forced opposite
values. Among free children the suffixes are unique. The residual state
records the last six symbols of free and mixed words and relative probe
locations. It repeats at lengths seven and fourteen. Stable pairs never
return to this state, so the finite check extends by induction.

For lengths two through fourteen the numbers of singleton signatures are
$3,3,3,4,4,3,4,5,5,5,4,4,3$. With $D$ singletons the count is
$(A_N+D)/2$, at most two above the baseline since $D\le5$.

## Reproduce

Run from the repository root with Python and the standard library.

```sh
python -m asdn.persistent_windows
python -m unittest -v test_persistent_windows
```

The implementation ranks stable pairs in three blocks and appends a small
list of exceptional entries. It checks that each exceptional message has
a unique successor for each new drop. Given the public length, decoding
reverses the rank to find when the pair first formed. Only then is a probe
needed. The updater uses a bounded number of operations on growing integers.
Reconstructing a layout from length alone and recovering all answers each
take a linear number of such operations.

The tests include direct peak checks, process restarts and a 10,001-join
stream. These checks establish properties of a synthetic information
channel. They do not measure agent reasoning, independent experimental
replication or the cost of preserving the underlying archive.
