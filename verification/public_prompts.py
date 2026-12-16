"""V115 offline formatting for frozen, finite public vocabularies.

Only an upstream V106 auditor may supply immutable accepted turns. The
types describe inputs, not proof of provenance. This module cannot audit,
dispatch, observe, score, or authorize a retry. Any error ends the chain.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


_FIRST = """Use only this message. No tools, workspace, files, searches or other agents.
{public_task}
Choose a draft forecast and one affordable question, or stop.
Return one line only. Replace each <...> with its value.
ASK <question_id> <draft>
STOP"""

_SECOND = """Use only this message. No tools, workspace, files, searches or other agents.
{public_task}
Draft {draft}
Question {question_id}
Answer {answer}
Keep the draft, supply a complete replacement forecast, or stop.
Return one line only. Replace <forecast> with its value.
RETAIN
REPLACE <forecast>
STOP"""


class AcceptedTurn(Protocol):
    """Read-only snapshot supplied after a successful full recipient audit."""

    start: str
    launch: str
    received: str
    final: str
    accepted: bool


class CommittedAnswer(Protocol):
    """The service binds one answer to the original request before release."""

    start: str
    first_launch: str
    question: str
    value: str


def _token(value: str) -> bool:
    return (type(value) is str and bool(value) and value.isascii()
            and value.isprintable() and " " not in value)


@dataclass(frozen=True)
class PublicRules:
    text: str
    forecasts: frozenset[str]
    # Only affordable question IDs, paired with their allowed answer codes.
    answers: frozenset[tuple[str, str]]

    def __post_init__(self) -> None:
        if type(self.text) is not str or not self.text.strip():
            raise ValueError("missing public task")
        if (type(self.forecasts) is not frozenset or not self.forecasts
                or not all(_token(v) for v in self.forecasts)
                or type(self.answers) is not frozenset or not self.answers
                or not all(type(pair) is tuple and len(pair) == 2
                           and all(map(_token, pair)) for pair in self.answers)):
            raise ValueError("invalid frozen vocabulary")

    def first_packet(self) -> str:
        return _FIRST.format(public_task=self.text)

    # Syntax only. Neither input text nor parsed values authorize a transition.
    def _parse_request(self, text: str) -> tuple[str, str] | None:
        fields = _fields(text)
        if fields == ["STOP"]:
            return None
        if (len(fields) != 3 or fields[0] != "ASK"
                or not any(q == fields[1] for q, _ in self.answers)
                or fields[2] not in self.forecasts):
            raise ValueError("invalid request")
        return fields[1], fields[2]

    def _render_second(self, question: str, draft: str, answer: str) -> str:
        if (not all(map(_token, (question, draft, answer)))
                or draft not in self.forecasts or (question, answer) not in self.answers):
            raise ValueError("invalid public fields")
        return _SECOND.format(public_task=self.text, draft=draft,
                              question_id=question, answer=answer)

    def _parse_decision(self, text: str, draft: str) -> tuple[str, str] | None:
        if not _token(draft) or draft not in self.forecasts:
            raise ValueError("invalid draft")
        fields = _fields(text)
        if fields == ["STOP"]:
            return None
        if fields == ["RETAIN"]:
            return "RETAIN", draft
        if (len(fields) == 2 and fields[0] == "REPLACE"
                and fields[1] in self.forecasts):
            return "REPLACE", fields[1]
        raise ValueError("invalid decision")


def _fields(text: str) -> list[str]:
    if type(text) is not str:
        raise ValueError("expected one text response")
    # No trimming, whitespace normalization, extraction or trailing newline.
    return text.split(" ")


def _audited_text(turn: AcceptedTurn, start: str, launch: str, packet: str) -> str:
    if (turn is None or turn.accepted is not True
            or type(start) is not str or not start.strip()
            or type(launch) is not str or not launch.strip()
            or turn.start != start or turn.launch != launch
            or turn.received != packet or type(turn.final) is not str):
        raise ValueError("missing or mismatched audited turn")
    return turn.final


@dataclass(frozen=True)
class Chain:
    rules: PublicRules
    start: str
    first_launch: str

    def request(self, first: AcceptedTurn) -> tuple[str, str] | None:
        text = _audited_text(first, self.start, self.first_launch, self.rules.first_packet())
        return self.rules._parse_request(text)

    def _handoff(self, first: AcceptedTurn, reply: CommittedAnswer) -> tuple[str, str]:
        request = self.request(first)
        if request is None:
            raise ValueError("request stopped")
        question, draft = request
        if (reply is None or reply.start != self.start
                or reply.first_launch != self.first_launch or reply.question != question):
            raise ValueError("missing or mismatched committed answer")
        return self.rules._render_second(question, draft, reply.value), draft

    def second_packet(self, first: AcceptedTurn, reply: CommittedAnswer) -> str:
        return self._handoff(first, reply)[0]

    def decision(self, first: AcceptedTurn, reply: CommittedAnswer,
                 second_launch: str, second: AcceptedTurn) -> tuple[str, str] | None:
        """Return the reported action and resolved forecast, or None for STOP."""
        if second_launch == self.first_launch:
            raise ValueError("reused launch")
        packet, draft = self._handoff(first, reply)
        text = _audited_text(second, self.start, second_launch, packet)
        return self.rules._parse_decision(text, draft)
