# How pairing changes the minimum number of observations

Two spectra can each require a separate lookup in isolation. If the design
guarantees that their hidden values differ, one lookup answers both questions.
How much does the successor lose if this guarantee holds only in probability?

For $n\ge2$ groups of two records, the exact worst-case lookup counts are

| Joint sampling law | Read before the question | Read after the question | Best probability of guessing all answers without reads |
| --- | ---: | ---: | ---: |
| Opposite records guaranteed | $n$ | $n-1$ | $2^{-(n-1)}$ |
| Opposite with probability $1/2 < p < 1$ | $2n$ | $2(n-1)$ | $(p/2)^{n-1}$ |
| Independent fair records | $2n$ | $2(n-1)$ | $4^{-(n-1)}$ |

All three designs have identical one-record distributions. Their difference
is visible only in the joint law. The counts allow evidence to be shared
across records.

## A spectrum with two possible questions

Each record has four successive pairs of intensities $(s,2s)$, with scales
$(5,x,27,54)$. Public information includes the possible scales, the group
membership, the sampling law and the question rule. The value of $x$ in
each record remains hidden. There is no history-specific message, ordering
cue or access to other evidence. One lookup reveals a single comparison bit
at a chosen join between pairs. At most one lookup is allowed per record.

A window of three consecutive pairs passes if its six values first weakly
increase and then weakly decrease. The peak may be at an endpoint.

| $x$ | First window | Pass | Second window | Pass |
| ---: | --- | ---: | --- | ---: |
| 5 | 5, 10, 5, 10, 27, 54 | 0 | 5, 10, 27, 54, 54, 108 | 1 |
| 12 | 5, 10, 12, 24, 27, 54 | 1 | 12, 24, 27, 54, 54, 108 | 1 |

Only the first join can drop. The first verdict is the complement of
the drop bit. The second verdict is always one.

Groups are mutually independent. In each group, choose the first scale $x$
fairly from the two possibilities. The second record has the other value
with probability $p\in[1/2,1]$ and the same value otherwise. The order is
preserved. Independently select a uniform control group. Ask for the second
window in that group and the first window in all other groups. The successor
must return **all** $2n$ verdicts in order. In the early regime every
lookup precedes disclosure of the control index. In the late regime every
lookup follows disclosure. A lookup may depend on previous replies.

## Lower bound and attaining rule

For $p=1$, there is one free bit per group. For every $p<1$, there are
two independently variable coordinates in the support, even if they are
strongly correlated in probability. Write $b=1$ in the first case and
$b=2$ in the second.

After disclosure there are $2^{b(n-1)}$ possible answer vectors for the
fixed control. Before disclosure, the answers for **all possible controls**
must be recoverable from the same transcript. Two distinct hidden assignments
differ in some group. Choosing another group as control exposes the
difference. Hence $2^{bn}$ different transcripts are necessary. A binary
decision tree of depth $r$ has at most $2^r$ leaves, even when later
addresses depend on previous replies. Randomization cannot lower the
zero-error bound on this finite support.

One first-join lookup per relevant group suffices under guaranteed
opposition because the other verdict is forced. For $p<1$, read both first
joins. Before disclosure all groups are relevant. Afterwards only the
$n-1$ noncontrols are relevant. These rules attain both bounds. For $n=1$
the only possible group is always the control, and zero lookups suffice.

## Optimal accuracy with fewer reads

For a noncontrol group the best probabilities of getting both answers
right after zero, one or two distinct first-join reads are

$$
z_0=p/2,\qquad z_1=p,\qquad z_2=1.
$$

Without observations the two opposite orders tie for highest probability.
With one observation the opposite value is a best prediction for its
partner. With two, both values are known. In particular the optimal
no-read probability is $(p/2)^{n-1}$.

Let $u,s,d$ count untouched, singly read and doubly read groups. The
budget imposes $s+2d\le r$. After disclosure maximize $z_0^u z_1^s$
over $u+s+d=n-1$. Before disclosure maximize

$$
z_0^u z_1^s\,\frac{u/z_0+s/z_1+d}{n},
\qquad u+s+d=n.
$$

The second expression averages over which factor becomes irrelevant on
disclosure. At any leaf of a deterministic adaptive tree, the only
constraints on hidden values are the observed comparisons. The next
address was determined by those comparisons. Thus the remaining posterior
still factors by group, and the best conditional probability depends
only on the counts. Before disclosure the control remains uniform at
every such leaf. No mixture of leaves can exceed the largest displayed
value. A fixed allocation attaining the maximum followed by the most
probable completions realizes that value. Constant comparisons can be
discarded. Extra reads can be ignored.

For a fixed number of early reads $r$, put $A=(2n-r)/p$. Replacing
two singles by one double and one untouched group multiplies success by
$(A+d+1)/(2p(A+d))$. This ratio decreases as $d$ increases. Starting
at the smallest feasible $d$, take the replacement while it improves
success. After disclosure the ratio is simply $1/(2p)$, so spreading
reads across noncontrols first is optimal.

With two groups and two early reads, reading one record per group gives
$p$. Reading both records in one group gives $1/2+p/4$. The better
allocation switches at $p=2/3$.

## Why a successful run cannot identify the number of bits used

For six groups at $p=1$, five late reads are sufficient. At $p=1/2$ the
same budget gives optimal all-correct probability $1/32$. At $p=0.99$
it gives $0.99^5\approx0.951$, but guaranteeing correctness still requires
ten late reads. A single broken pairing assumption changes the zero-error
requirement even if the chance of seeing an error stays small.

These are conditional statements about the specified distribution and
access permissions. If the opposite records are sorted by value, their
positions already disclose the answers. If the rules prohibit sharing
evidence across records, the pooled shortcut is unavailable. An accurate
transcript alone cannot establish the reasoning used to produce it.

## Reproduction

The accompanying standard-library implementation computes the exact
fractions and supplies executable early and late rules. The independent
finite check constructs the intensities, scores windows directly and
searches over adaptive decision trees through three groups at five
probabilities. It also verifies both exact rules for all 384 paired and
24,576 independent six-group assignments including control choices.
The proof above covers arbitrary group counts. All inputs are synthetic.
No model calls or prior experimental records are required.

Run the [implementation](pooled_spectra.py) and [tests](../test_pooled_spectra.py)
from the repository root.

```sh
python -m asdn.pooled_spectra
python -m unittest -v test_pooled_spectra
```
