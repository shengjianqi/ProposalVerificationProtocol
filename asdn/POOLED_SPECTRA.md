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

## How many bits must precede the question?

The answer depends on what the sender can still access. Consider three
groups with all four combinations of the two hidden values possible per group.
The reader may make two lookups after learning the control. The sender
must choose a message before learning it.

| Sender's task | Minimum bits | Implementation |
| --- | ---: | --- |
| Encode all three groups from the full archive | 3 | `Layout.encode` |
| Keep the record ready to accept another group without archive access | 4 | `ContinuingLayout.append` |
| Finish on arrival of group 3 using only a minimum continuing summary of groups 1 and 2 | 4 | `TerminalLayout.close` |

The last two numbers can differ. With three lookups instead of two,
the three minima become 2, 3 and 2 bits respectively.

Now allow a fixed-length message about the archive **before** the control
is chosen and up to $r$ one-bit lookups **afterwards**. All other access
rules are unchanged. For $n\ge 2$ let $b=1$ under guaranteed opposition
and $b=2$ otherwise. The minimum length for zero error is

$$
L(n,b,r)=\max\left\{0,nb-\left\lfloor\frac{nr}{n-1}\right\rfloor\right\}.
$$

For a single group both answers are constant, so no message is needed.

| Six groups, late read cap | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bits if opposition is guaranteed | 6 | 5 | 4 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Bits with full support | 12 | 11 | 10 | 9 | 8 | 6 | 5 | 4 | 3 | 2 | 0 |

In particular, a single bit of advance information cannot save even
one lookup from the zero-message budget. Two bits suffice. If the control
were already known to the sender, one bit would suffice. The gap comes
from having to serve every possible control with the same message.

**Converse.** Fix any nonempty set $S$ of histories assigned to one
message. For control $i$, the answers determine the history in the
other $n-1$ groups. Hence the projection $S_{-i}$ obtained by deleting
group $i$ has size at most $2^r$, by the decision-tree argument above.
This holds even if the reader spends some lookups on the control group.

For completeness, draw $X$ uniformly from $S$ just for counting, and
measure entropy in bits. In the chain rule for $H(X_{-i})$, each group
$j\ne i$ contributes at least $H(X_j\mid X_1,\ldots,X_{j-1})$, since
omitting a conditioning variable cannot decrease conditional entropy.
Summing over controls counts each such term $n-1$ times. Therefore

$$
(n-1)\log_2 |S|\le \sum_i H(X_{-i})
\le \sum_i\log_2 |S_{-i}|\le nr.
$$

This is the discrete Loomis–Whitney projection bound. A message of
length $L$ has at most $2^L$ values, whose classes must cover all
$2^{nb}$ histories. Thus $L\ge nb-nr/(n-1)$, and rounding up gives
the claimed lower bound. No restriction to linear or coordinate
encoders was used.

**Construction.** Send the first $L$ free drop bits in round-robin
order across groups. Send the first member of each group before any
second member. The layout is public. Each group has at most
$\lceil L/n\rceil$ stored bits. Once the control is known, read every
missing free bit outside that group and complement partners when forced.
At most $b(n-1)-L+\lceil L/n\rceil$ reads are needed. This equals
$b(n-1)-\lfloor L(n-1)/n\rfloor$, at most $r$ by the formula for $L$.
No address or question-dependent advice is included in the message.

The [encoder and decoder](pooled_message.py) use only first-join bits.
The [checks](../test_pooled_message.py) cover 272,640 six-group combinations
of history, control and budget. For small instances they also examine
every nonempty subset of histories as a possible message class, using
the number of distinct answers computed from the intensities.

## What must survive the next observation?

Suppose one more group may arrive before a question is asked. The updater
sees only the old message and the new group. No archive reads or results
of previous questions enter the update. At any stopping point, the reader
learns the control index and may then make at most $r$ lookups. Group count,
sampling law and lookup cap are public. All groups obey the same law.

The minimum number of bits at any prefix of $n\ge 1$ groups that must
allow at least one more update is

$$
P(n,b,r)=\max\{0,nb-r\}.
$$

One possible addition already forces the full cost of indefinite
continuation **at the current prefix**, with a fixed read cap. This
compares message lengths at the same prefix. It does not bound the total
space needed as groups accumulate. A sender with access to the entire
archive at the final step can use $L$. An updater limited to an earlier
message and incoming data need not be able to do so.

**Necessity.** Append the same admissible group to every old history.
Select that new group as control. All old groups now receive the first
question, revealing all $nb$ old free bits through their correct answers.
Two histories with the same message still have the same updated message,
however much space the updater receives. From that message, at most
$2^r$ leaves can distinguish old histories. A prefix of $m$ bits must
therefore satisfy $2^{m+r}\ge 2^{nb}$. The argument needs only this
one extension and one possible control.

**Sufficiency.** Write free bits in order of arrival, first member
before second. Omit the first $r$ positions, or all positions if fewer
have arrived. Append just the incoming free bits beyond this cutoff.
Their positions follow from the public count. Induction gives exactly
the suffix of length $P$ at every prefix. After disclosure, read the
omitted coordinates outside the control. There are at most $r$.
This construction simultaneously attains every prefix minimum, with no
advance knowledge of the stopping time.

For $n\ge 2$ the extra cost $P-L$ equals
$\min\{P,\lfloor r/(n-1)\rfloor\}$. It is at most $b$ bits, with equality
when $r=b(n-1)$. The past need only be recoverable within the lookup
budget, even though any of it may become relevant.

| Five late reads | Six groups, fresh encoding | Six groups, allow growth | Seven groups, fresh encoding | Seven groups, allow growth |
| --- | ---: | ---: | ---: | ---: |
| Guaranteed opposition | 0 | 1 | 2 | 2 |
| Full support | 6 | 7 | 9 | 9 |

With guaranteed opposition an empty six-group message suffices today.
After the same seventh group arrives as control, 64 old answer vectors
must be distinguished with at most 32 leaves. With full support a six-bit
message supplies at most $64\times32=2048$ combinations for 4096 vectors.
In both cases one extra bit **before** the addition suffices. Giving the
updater more space afterwards cannot repair the loss.

The checks compare each updated suffix to a fresh encoding, then score
the answers from intensities at every prefix. They cover every seven-group
history at five reads and every four-group history for caps from zero
through one more than the total number of free bits. This is a property
of the specified constructed spectra and access rules.

### Why the final sender's access matters

Take three groups with full support and two late reads. A sender who
can see all three groups needs three bits. Saving the first member of
each group attains this static bound. In contrast, insist on minimum
continuing lengths at the two earlier prefixes. These are zero and two
bits. Because the first message is empty, every final message can depend
only on groups 2 and 3. Even if the stopping point is announced, four
bits are now necessary.

Indeed, suppose two different ordered pairs of groups 2 and 3 share a
final message. Choose one of these groups on which the pairs differ and
make the *other* group the control. The four choices for group 1 remain
possible for each pair. This gives eight different required answers with
the same message, but two adaptive binary reads have only four leaves.
Thus all 16 ordered pairs need distinct messages. Retaining all bits of
groups 2 and 3 and reading group 1 when relevant attains four bits.
The extra bit arises from an earlier loss of access, even though the
questions and read budget at the end are identical.

### The exact cost of stopping

Suppose every proper prefix uses its minimum continuing length. On the
arrival of group $n\ge2$, the updater learns that this group is the last.
It has only the previous message and this group. The reader learns the
control later. Set $k=P(n-1,b,r)=\max\{0,b(n-1)-r\}$. The minimum final
length over all such schemes is

$$
T(n,b,r)=k+\min\{k,b\}.
$$

**Construction.** Keep the $k$ bits of the continuing suffix and append
the first $\min\{k,b\}$ free bits of the last group. When $k\ge b$,
only the first $r$ old bits are missing. When $0<k<b$, only the last
two groups have stored bits, $k$ in each. No control can remove more
than $k$ stored bits, leaving at least $k$ known bits among the
$b(n-1)$ needed. When $k=0$, reads alone suffice.

**Lower bound when $k\ge b$.** Just before the last two groups arrive,
the message length is $k-b$. Each class of old histories has at most
$2^r$ members by the continuing bound. Since there are $2^{k-b+r}$
old histories, every class has exactly $2^r$ members. For $n=2$ the
empty prefix is a single history. Write $C$ for the class and $y,z$
for the final groups. The terminal encoding is a function of $(C,y,z)$.
With $z$ as control, each fixed $(C,y)$ accounts for $2^r$ different
answers, using all available leaves. Distinct $(C,y)$ have disjoint
answer sets. Hence one terminal message determines $(C,y)$. Choosing
$y$ as control forces it to determine $(C,z)$ too. All triples must
therefore be distinguished, requiring $(k-b)+2b=k+b$ bits.

**Lower bound when $0<k<b$.** The message before the last two groups
is empty. For a fixed terminal message let $Y,Z$ be the sets of possible
values of the two groups. Making the last group the control gives
$2^{b(n-2)}|Y|\le 2^r$, so $|Y|\le 2^{b-k}$. Likewise $|Z|\le 2^{b-k}$.
Each message thus covers at most $2^{2(b-k)}$ of the $2^{2b}$ ordered
pairs. This requires at least $2k$ bits.

**Comparison.** A fresh encoder needs $L=k+\lceil k/(n-1)\rceil$.
For guaranteed opposition ($b=1$), $T=L$ throughout. For full support
($b=2$), stopping after minimum prefixes costs exactly one extra bit
when $n-1\le r\le 2n-4$, and nothing extra otherwise. This concerns
the best compatible choice of prefix codes. It does not assert that
every code of the same length can be updated.

The executable construction uses `TerminalLayout.close`. The finite checks
stop at every length through four groups and test all histories, controls
and read budgets through one past the number of free bits. For three
full-support groups with an empty first message, all 65,535 nonempty
subsets of final group pairs are checked as possible message classes.

### How much earlier storage buys back the last bit?

Consider exactly the range with a one-bit penalty, $b=2$ and
$n-1\le r\le 2n-4$. Announce a horizon $n$ before the first group arrives.
The reader may stop at any earlier prefix and ask any allowed question.
An update uses only the previous message and the incoming group. To reach
the fresh minimum $L=k+1$ at the horizon, where $k=2(n-1)-r$, the least
message length after $t$ groups is

$$
M_t=\max\{0,t+n-1-r\},\qquad 1\le t\le n.
$$

One scheme attains these minima simultaneously. Ignore the first
$r+1-n$ groups in the message, then append one first-member drop per
group. For $t<n$ there are at most $r$ unstored bits, even counting
the control. At $n$ there are $r+1$, but each possible control contains
at least one unstored bit that the reader can skip.

**Necessity.** For counting, take all $2n$ free bits independent and
uniform. Write $X$ for the first $t<n$ groups, $Y$ for the remaining
$s=n-t$ groups, $U$ for the prefix message and $F$ for the final one.
Since $F$ is computed from $(U,Y)$ and $Y$ is independent of $(X,U)$,
the final message can reveal at most $m$ bits about $X$ when $U$ has
length $m$. Hence $H(X\mid F)\ge 2t-m$. Also
$H(X,Y\mid F)\ge 2n-L=r+1$.

For each later group $i$ used as control, a depth-$r$ tree must recover
$(X,Y_{-i})$ given $F$. Sum the conditional entropies over these controls.
The chain rule counts $X$ in every term and each later group at least
$s-1$ times, since omitting an earlier conditioning variable cannot
reduce the entropy of a term. Thus

$$
sr\ \ge\ \sum_{i=1}^{s}H(X,Y_{-i}\mid F)
\ \ge\ (s-1)H(X,Y\mid F)+H(X\mid F)
\ \ge\ (s-1)(r+1)+2t-m .
$$

Rearranging gives $m\ge t+n-1-r$. This excludes shorter nonlinear
messages and allows adaptive reads. At $t=n$ the bound is the static
minimum itself.

**Price of planning.** At a proper prefix the excess over $P(t,2,r)$
is $\max\{0,\min(t+n-1-r,n-t-1)\}$. Its maximum is
$\lfloor k/2\rfloor$, attained at $t=\lfloor r/2\rfloor$. For six groups
and five reads, the shortest continuing prefixes have lengths 0, 0, 1,
3, 5. Planning for a six-bit final message requires 1, 2, 3, 4, 5.
Both schemes have five bits just before the end. Extra capacity at that
last prefix alone cannot restore what was discarded earlier. For
$r=n-1$, saving one final bit costs up to $\lfloor(n-1)/2\rfloor$ extra
bits relative to the continuing minimum at the same earlier step.
This measures the largest difference between the two length profiles,
not the maximum storage of the whole run.

### A single policy for every stopping time

Keep full support and a fixed read cap $r$. The updater learns only
whether the group just received is the last. The control is still
unknown. Every history must work with either flag. The public update
and decoding rules are fixed before data arrive. At a stop the updater
may compute a different message from the previous state and the new
group. The reader gets only this final message, the public parameters
and the control, with no transcript or earlier states. We count carried
bits, excluding working memory and public tables.

To match the fresh optimum at **every** possible end, the
minimum number of bits to carry forward after $t$ nonfinal groups is

$$
U_t=\max\{t,2t-r\}.
$$

For necessity, $2t-r$ follows by allowing one more group. If $r\ge2$
and $t\le r$, consider a stream ending at $n=r+1$. Even with advance
knowledge of that end the preceding bound requires $M_t=t$. The same
prefix must work for this end as for every other. For $r=0,1$ or
$t\ge r$, the first lower bound suffices.

For sufficiency, append the first drop of every group and the second
drop only for groups beyond the first $r$. This gives $U_t$ bits.
On stopping at $n$, retain the first $L(n,2,r)$ bits of this string.
For $n=1$ the answer is constant. For $2\le n\le r+1$ the fresh length
is at most $n$, so every retained bit comes from a different group.
If $L>0$, at least $L-1=2(n-1)-r$ retained bits survive removal of the
control. If $L=0$, the cap covers all relevant bits. For $n>r+1$ the
fresh length is $2n-r$, exactly the current length. Only $r$ bits are
missing in the entire archive. No step needs to retrieve a discarded
bit during an update.

Compared with the cheapest continuing scheme, the extra space at time
$t$ is $\max\{0,\min(t,r-t)\}$, peaking at $\lfloor r/2\rfloor$ bits.
For example, at five reads the policy carries two bits after two groups
even though stopping there would take zero. When the sixth group arrives,
it sends six bits if the stream ends and carries seven if it continues.
The same five-bit incoming state supports both decisions.

### What information does an optimal message preserve?

Fix $r\ge2$ and consider the possible end $n=r+1$. The final message
has $n$ bits. Every earlier continuing message at time $t<n$ has $t$
bits if the policy attains all the minima above. At each of these
stages, **every message leaves exactly two possibilities per group, in
every combination**. This statement concerns the set of compatible
histories, even when their probabilities differ.

**Final step.** For a nonempty message class $S$, take $X$ uniform on
$S$. The projection excluding group $i$ has at most $2^{n-1}$ elements
because the reader has only $n-1$ binary reads. The projection bound gives

$$
(n-1)\log_2 |S| \le \sum_i H(X_{-i}) \le n(n-1).
$$

Thus $|S|\le2^n$. Covering $4^n$ histories with $n$ bits forces equality
in every class. In particular $H(X_i\mid X_{-i})=n-(n-1)=1$ for each
$i$. Every term in the chain rule for $H(X)$ is at least one and the
sum is exactly $n$. Putting each group first in turn gives $H(X_i)=1$.
The joint entropy equals the sum of the marginal entropies, so the
groups are independent in this counting distribution. Their joint
support is a product. Uniformity on the product makes each factor
uniform, hence it has exactly two elements.

**Earlier steps.** Extend all histories in one prefix class by the
same suffix. Updates cannot separate those histories, so the prefix
class lies in the projection of one final class and has at most $2^t$
members. Covering $4^t$ prefixes with $t$ bits requires equality. Each
prefix class is therefore the entire projected product. In particular,
the next message determines the preceding class. Given one preceding
class, the new group must split into two pairs of values. Each pair
can be resolved by reading a coordinate on which its members differ.

**A field can depend on context.** With three groups and two reads,
save the first drop of group 1. If it is zero, save the first drop of
group 2, otherwise save the second. Save the first drop of group 3.
One read per noncontrol group completes the answers. No fixed nonconstant
Boolean function of group 2 alone can be obtained from every message,
since it would have to be constant along both rows and columns
of the two-by-two grid of drop values. The required two-way distinction
can thus depend on the earlier message.

The finite check enumerates all 216 maximal-size three-group classes
under the projection bounds, using relabeling to reduce the search to
27 containing the origin. It also checks the context-dependent example
on all 64 histories and three controls, and all 14 nonconstant Boolean
functions of the second group.

### Which continuing records work at every stop?

For full support, fixed $r\ge2$ and deterministic updates, the following
criterion is necessary and sufficient. At each time the continuing state
uses $U_t$ bits and admits an $L(t,2,r)$-bit answer message at every
possible end **if and only if**, up to public bijections of state names,
the update retains the parent state and appends

* for $t\le r$, one label of a partition of the four incoming values
  into two pairs, chosen as a function of the parent and time,
* for $t>r$, both incoming bits.

**Necessity.** Through time $r$ the product result above applies.
Appending a fixed input to a whole parent class maps it into one
child. The child's projection onto the old groups has exactly the
parent's size, so that projection equals the parent. Its last factor
has size two. Thus each child identifies one parent and two inputs.

At every continuing time $t\ge r$, append one fixed future group and
end with that group as control. All histories in a given current class
then have the same final message and must be distinguished using at most
$r$ reads. Each class has at most $2^r$ histories. Since $U_t=2t-r$,
every class has exactly this size. For $t>r$ one parent with one fixed
incoming value already fills an entire child. Two distinct such blocks
cannot merge. In particular, at $r+1$ continuing keeps both new bits
even though stopping needs only one of them.

**Sufficiency.** Invert the public transitions to recover the labels
in order, naming the branch containing 00 zero, followed by the raw
pairs. Send just the first $L(n,2,r)$ bits at the end. For $n\le r+1$
these are labels of successive groups, with the first raw bit serving
as a label at $n=r+1$. Each retained label identifies two alternatives
given the preceding labels. Even a control's label is available for
interpreting later labels. For each other labelled group, read one
coordinate on which the two alternatives differ. Read both coordinates
of any unlabelled noncontrol group. For $L>0$ the cost is at most
$2(n-1)-(L-1)=r$ and for $L=0$ it is at most $2(n-1)\le r$.
For $n>r+1$ the whole record fits, leaving at most one read for each
of the first $r$ groups. This constructs one optimal stopping rule.
The criterion classifies continuing states only.

**Direct check at two reads.** The [test](../test_pooled_message.py)
enumerates all $16$ first and $4^8$ second transition tables, including
unused states. With group 3 as control each second state can contain at
most four histories. Thus all four states must contain four each and
cannot share a terminal name. For each state the test partitions the
four incoming values in every possible way. It checks each block by
searching depth-two decision trees for each control, allowing even a
read of the control. This computes the fewest terminal names without
assuming the split criterion.

| Minimum terminal names at group 3 | Pairs of transition tables |
| ---: | ---: |
| 8 | 1,296 |
| 12 | 10,368 |
| 16 | 20,352 |

The remaining pairs fail the four-history bound. The 1,296 pairs
that attain three bits agree exactly with the criterion, including
state names. Counts refer to labelled tables, with no probability
assigned to them. Separate checks reverse state names and test all
27 split trees on every history and control through four groups.
A four-read tree through six groups also exercises stopping with only
a proper prefix of the labels.

## Reproduction

The accompanying standard-library implementation computes the exact
fractions and supplies executable early and late rules. The independent
finite check constructs the intensities, scores windows directly and
searches over adaptive decision trees through three groups at five
probabilities. It also verifies both exact rules for all 384 paired and
24,576 independent six-group assignments including control choices.
The proof above covers arbitrary group counts. All inputs are synthetic.
No model calls or prior experimental records are required.

Run the [lookup calculations](pooled_spectra.py), [message encoders](pooled_message.py)
and their tests from the repository root.

```sh
python -m asdn.pooled_spectra
python -m asdn.pooled_message
python -m unittest -v test_pooled_spectra test_pooled_message
```
