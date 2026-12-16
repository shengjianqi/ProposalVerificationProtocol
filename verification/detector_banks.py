"""Pure V120 calculations for inputs already approved by the calling service.

No question or forecast selection, sampling, audit, persistence or verdict.
The service owns provenance, precommitment, freshness and the single use
of the returned confirmation probability.
"""

from dataclasses import dataclass
from fractions import Fraction
from math import comb


PULSES = 383
CUTOFF = 231


def _check_signs(values: tuple[int, ...], size: int) -> None:
    if (type(values) is not tuple or len(values) != size
            or any(type(x) is not int or x not in (-1, 1) for x in values)):
        raise ValueError("expected a fixed-length tuple of integer signs")


@dataclass(frozen=True)
class Codes:
    """The same prebound mapping must be used for both public prompts."""

    q33: str
    q51: str
    f58: str
    f38: str

    def __post_init__(self) -> None:
        if (any(type(v) is not str for v in (self.q33, self.q51, self.f58, self.f38))
                or {self.q33, self.q51} != {"Q0", "Q1"}
                or {self.f58, self.f38} != {"F0", "F1"}):
            raise ValueError("invalid code permutation")

    def answer(self, question: str, first: tuple[int, ...], second: tuple[int, ...]) -> str:
        """Two banks on one diagnostic pulse, reported in bank order."""
        if type(question) is not str or question not in (self.q33, self.q51):
            raise ValueError("unknown question")
        r, s = (3, 3) if question == self.q33 else (5, 1)
        _check_signs(first, r)
        _check_signs(second, s)
        return f"{first.count(1)}/{second.count(1)}"


def tie_probability() -> Fraction:
    """Exact V119 fraction under the no-improvement boundary 9/16."""
    def mass(k: int) -> int:
        return comb(PULSES, k) * 9**k * 7**(PULSES - k)

    above = sum(mass(k) for k in range(CUTOFF + 1, PULSES + 1))
    gamma = Fraction(16**PULSES - 20 * above, 20 * mass(CUTOFF))
    if not 0 <= gamma <= 1:
        raise ArithmeticError("inconsistent prespecified cutoff")
    return gamma


@dataclass(frozen=True)
class Score:
    agreements: int
    favorable: int
    mean_loss_reduction: Fraction
    confirmation_probability: Fraction


@dataclass(frozen=True)
class BoundForecast:
    """Construct from the resolved filing before accepting validation pairs."""

    codes: Codes
    code: str

    def __post_init__(self) -> None:
        if (type(self.codes) is not Codes or type(self.code) is not str
                or self.code not in (self.codes.f58, self.codes.f38)):
            raise ValueError("unresolved forecast")

    @property
    def agreement_probability(self) -> Fraction:
        return Fraction(5 if self.code == self.codes.f58 else 3, 8)

    def score(self, pairs: tuple[tuple[int, int], ...]) -> Score:
        if type(pairs) is not tuple or len(pairs) != PULSES:
            raise ValueError("expected the complete validation block")
        agreements = 0
        for pair in pairs:
            _check_signs(pair, 2)
            agreements += int(pair[0] == pair[1])
        k = agreements if self.code == self.codes.f58 else PULSES - agreements
        # Reference loss is 16/64. Filed loss is 9/64 or 25/64.
        gain = Fraction(16 * k - 9 * PULSES, 64 * PULSES)
        probability = tie_probability() if k == CUTOFF else Fraction(int(k > CUTOFF))
        return Score(agreements, k, gain, probability)
