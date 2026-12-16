"""V122. One approved mapping for both public turns and the bound scorer.

Use as verification.detector_task. The caller retains the immutable mapping,
the registered launch links, the audited turns and the committed answer.
This module cannot supply any of those records or authorize validation.
"""

from __future__ import annotations

from dataclasses import InitVar, dataclass, field
from hashlib import sha256

from .detector_banks import BoundForecast, Codes
from .public_prompts import AcceptedTurn, Chain, CommittedAnswer, PublicRules


_BODY_SHA256 = "fd701f152da45f68970846830f24eb7fd6416ac1fd4e22f9a32e3ff2e8af68b2"


def _public_rules(template: str, codes: Codes) -> PublicRules:
    if type(template) is not str or type(codes) is not Codes:
        raise ValueError("missing public text or approved mapping")
    body = template.replace("\r\n", "\n").removesuffix("\n")
    if sha256(body.encode("ascii")).hexdigest() != _BODY_SHA256:
        raise ValueError("unexpected V120 public text")
    text = body.format(q33=codes.q33, q51=codes.q51, f58=codes.f58, f38=codes.f38)
    answers = frozenset(
        (question, f"{i}/{j}")
        for question, r, s in ((codes.q33, 3, 3), (codes.q51, 5, 1))
        for i in range(r + 1)
        for j in range(s + 1)
    )
    return PublicRules(text, frozenset((codes.f58, codes.f38)), answers)


@dataclass(frozen=True)
class DetectorTask:
    codes: Codes
    start: str
    first_launch: str
    template: InitVar[str]
    chain: Chain = field(init=False)

    def __post_init__(self, template: str) -> None:
        if any(type(v) is not str or not v.strip() for v in (self.start, self.first_launch)):
            raise ValueError("missing registration")
        rules = _public_rules(template, self.codes)
        object.__setattr__(self, "chain", Chain(rules, self.start, self.first_launch))

    def diagnostic_answer(self, first: AcceptedTurn, bank1: tuple[int, ...],
                          bank2: tuple[int, ...]) -> str:
        """Calculate the answer for the service to commit to this request."""
        request = self.chain.request(first)
        if request is None:
            raise ValueError("no diagnostic after STOP")
        question, _ = request
        return self.codes.answer(question, bank1, bank2)

    def bind_filing(self, first: AcceptedTurn, reply: CommittedAnswer,
                    second_launch: str, second: AcceptedTurn) -> tuple[str, BoundForecast] | None:
        """Use only the decision decoded against both original public packets."""
        decision = self.chain.decision(first, reply, second_launch, second)
        if decision is None:
            return None
        action, resolved_code = decision
        return action, BoundForecast(self.codes, resolved_code)
