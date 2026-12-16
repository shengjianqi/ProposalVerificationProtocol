"""Single-start V120 journal with post-commit sampling. No dispatcher.

Only a successful transition return may authorize its next external action.
Reading a record never renews that authorization. Use one locked absolute
path in private custody. Never recreate it after loss or uncertain storage.
The caller must qualify a V106 source and retain the original evidence.
"""

from contextlib import closing
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import secrets
import sqlite3
from time import time_ns
from typing import Protocol

from .detector_banks import BoundForecast, Codes, PULSES
from .detector_task import DetectorTask
from .public_prompts import AcceptedTurn, _audited_text


class MissingAudit(RuntimeError):
    """No usable recipient record was supplied for this launch."""


class AuditMismatch(RuntimeError):
    """The supplied record conflicts with the committed history."""


class InvalidReply(ValueError):
    """The audited response does not follow the locked grammar."""


class ApprovedStart(Protocol):
    """Terms read from an independently frozen lock by the qualified custodian."""

    lock: str
    path: Path
    start: str
    source_reference: str
    first_launch: str
    second_launch: str
    deadline_ns: int
    template: str


class Custodian(Protocol):
    """External authority for the lock and both V106 turns. No local fallback."""

    def require_lock_and_source(self, lock: str) -> ApprovedStart: ...
    def audited_turn(self, start: str, launch: str) -> tuple[str, AcceptedTurn]: ...


@dataclass(frozen=True)
class _Answer:
    start: str
    first_launch: str
    question: str
    value: str


def _required(value: str) -> str:
    if type(value) is not str or not value.strip():
        raise ValueError("missing reference")
    return value


def _append(db, phase, data):
    db.execute("INSERT INTO events VALUES (?, ?, ?)",
               (phase, time_ns(), json.dumps(data, allow_nan=False, sort_keys=True)))


def _history(db):
    return {key: json.loads(raw) for key, raw in
            db.execute("SELECT phase, data FROM events ORDER BY rowid")}


def _pulse(mechanism: str, r: int, s: int) -> tuple[int, ...]:
    """Use one common sign and a disjoint two-bit error code per reading."""
    if mechanism not in ("same", "opposite") or (r, s) not in ((3, 3), (5, 1), (1, 1)):
        raise ValueError("invalid pulse specification")
    bits = secrets.randbits(1 + 2 * (r + s))
    first = 1 if bits & 1 else -1
    second = first if mechanism == "same" else -first
    return tuple(
        (first if i < r else second) * (-1 if ((bits >> (1 + 2*i)) & 3) == 0 else 1)
        for i in range(r + s)
    )


_CLOSED = {"failed", "stopped", "done"}


@dataclass(frozen=True)
class DetectorService:
    path: Path
    lock: str
    start: str
    custodian: Custodian

    def __post_init__(self):
        if not self.path.is_absolute():
            raise ValueError("use the locked absolute path")
        _required(self.lock)
        _required(self.start)

    def _connect(self, mode):
        return sqlite3.connect(self.path.as_uri() + "?mode=" + mode,
                               uri=True, timeout=0, isolation_level=None)

    def _approved(self):
        # Only the external custodian can qualify a source for both launches.
        if self.custodian is None:
            raise PermissionError("no recipient evidence provider")
        terms = self.custodian.require_lock_and_source(self.lock)
        if terms is None:
            raise PermissionError("unqualified lock or recipient evidence source")
        path = self.path.resolve()
        if (self.path != path or terms.path != path or _required(terms.lock) != self.lock
                or _required(terms.start) != self.start):
            raise PermissionError("path or registration outside the approved lock")
        first = _required(terms.first_launch)
        second = _required(terms.second_launch)
        if first == second:
            raise ValueError("launch references must be distinct")
        deadline = terms.deadline_ns
        if type(deadline) is not int or deadline <= time_ns():
            raise TimeoutError("missing or expired locked deadline")
        return dict(lock=self.lock, path=str(path), start=self.start,
                    source_reference=_required(terms.source_reference),
                    first_launch=first, second_launch=second, deadline_ns=deadline,
                    template=_required(terms.template))

    def _read(self, db):
        events = _history(db)
        initial = events["registered"]
        if (initial["start"], initial["lock"], initial["path"]) != (
                self.start, self.lock, str(self.path.resolve())):
            raise ValueError("unexpected registration")
        return events

    def status(self):
        """Read-only recovery. No private readings, packets or sampling rights."""
        with closing(self._connect("ro")) as db:
            events = self._read(db)
        last = next(reversed(events))
        if last == "done":
            return last, {"confirmed": events[last]["confirmed"]}
        if last == "failed":
            reason = events[last]["reason"]
            category = reason if reason in (
                "MissingAudit", "AuditMismatch", "InvalidReply", "TimeoutError"
            ) else "ServiceFailure"
            return last, {"stage": events[last]["stage"], "category": category}
        if last == "stopped":
            return last, {"stage": events[last]["stage"]}
        return last, None

    def reserve_first(self) -> str:
        """No caller-supplied labels, mechanism, launch IDs or deadlines."""
        approved = self._approved()
        # A crash after exclusive creation leaves an unusable reservation.
        self.path.open("xb").close()
        with closing(self._connect("rw")) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE events (phase TEXT PRIMARY KEY, at_ns INTEGER, data TEXT)")
            _append(db, "registered", approved)
            db.commit()

        def bind(events):
            terms = events["registered"]
            # One uniform three-bit word after the durable one-shot claim.
            bits = secrets.randbits(3)
            mechanism = "opposite" if bits & 1 else "same"
            questions = ("Q1", "Q0") if bits & 2 else ("Q0", "Q1")
            forecasts = ("F1", "F0") if bits & 4 else ("F0", "F1")
            codes = Codes(*questions, *forecasts)
            task = DetectorTask(codes, self.start, terms["first_launch"], terms["template"])
            packet = task.chain.rules.first_packet()
            data = dict(mechanism=mechanism, codes=asdict(codes),
                        template=terms["template"], launch=terms["first_launch"],
                        packet=packet, pulses=384, readings=772, level="1/20", rights=1,
                        source="secrets.randbits/secrets.randbelow")
            return "first_reserved", data, packet

        return self._step("registered", bind)

    def _step(self, expected, compute):
        """Claim before processing. A crash in a claimed phase permits only failure."""
        claim = "claimed_" + expected
        with closing(self._connect("rw")) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            events = self._read(db)
            if next(reversed(events)) != expected or expected in _CLOSED:
                raise RuntimeError("out of sequence or already consumed")
            _append(db, claim, {})
            db.commit()
            deadline = events["registered"]["deadline_ns"]
            try:
                if self._approved() != events["registered"]:
                    raise PermissionError("changed approval or recipient evidence source")
                if time_ns() >= deadline:
                    raise TimeoutError("start expired")
                phase, data, result = compute(events)
                db.execute("BEGIN IMMEDIATE")
                if next(reversed(self._read(db))) != claim:
                    raise RuntimeError("claim no longer current")
                if time_ns() >= deadline:
                    raise TimeoutError("start expired")
                _append(db, phase, data)
                db.commit()
            except Exception as error:
                db.rollback()
                self.fail(claim, type(error).__name__)
                raise
            # A slow commit must not release a packet after its deadline.
            if phase in ("first_reserved", "second_reserved") and time_ns() >= deadline:
                self.fail(phase, "packet expired before release")
                raise TimeoutError("packet expired before release")
            return result

    def fail(self, expected: str, reason: str) -> None:
        """Close a missing audit, lost reservation or interrupted action without refund."""
        with closing(self._connect("rw")) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            events = self._read(db)
            if next(reversed(events)) != expected or expected in _CLOSED:
                raise RuntimeError("stale failure report")
            _append(db, "failed", dict(stage=expected, reason=_required(reason)))
            db.commit()

    def _receipt(self, events, stage):
        """Read an immutable archive entry. Never request another response."""
        launch = events[stage + "_reserved"]["launch"]
        packet = events["first_reserved" if stage == "first" else "answered"]["packet"]
        try:
            reference, turn = self.custodian.audited_turn(self.start, launch)
            _required(reference)
            accepted = turn is not None and turn.accepted is True
        except TimeoutError:
            raise TimeoutError(stage) from None
        except Exception:
            raise MissingAudit(stage) from None
        if not accepted:
            raise MissingAudit(stage)
        try:
            text = _audited_text(turn, self.start, launch, packet)
        except (AttributeError, ValueError) as error:
            raise AuditMismatch(stage) from error
        evidence = dict(stage=stage, launch=launch, reference=reference,
                        final_sha256=sha256(text.encode("utf-8")).hexdigest())
        if stage == "second" and reference == events["first_evidence"]["reference"]:
            raise AuditMismatch("recipient record reused")
        return evidence, turn

    def _capture(self, stage: str) -> AcceptedTurn:
        # Commit the private reference before calling either grammar parser.
        def save(events):
            evidence, turn = self._receipt(events, stage)
            return stage + "_evidence", evidence, turn
        return self._step(stage + "_reserved", save)

    def _task(self, events):
        initial = events["first_reserved"]
        return DetectorTask(Codes(**initial["codes"]), self.start,
                            initial["launch"], initial["template"])

    def consume_diagnostic(self) -> None:
        """After first audit, spend once and commit the answer before release."""
        first = self._capture("first")

        def debit(events):
            task = self._task(events)
            if task.chain.rules.first_packet() != events["first_reserved"]["packet"]:
                raise AuditMismatch("first packet changed")
            try:
                request = task.chain.request(first)
            except ValueError as error:
                raise InvalidReply("first") from error
            if request is None:
                return "stopped", dict(stage="first"), None
            question, draft = request
            data = dict(question=question, draft=draft, pulses=1, readings=6)
            return "diagnostic_spent", data, (task, question)

        authorized = self._step("first_evidence", debit)
        if authorized is None:
            return
        task, question = authorized

        def record(events):
            if events["diagnostic_spent"]["question"] != question:
                raise ValueError("question changed after debit")
            r, s = (3, 3) if question == task.codes.q33 else (5, 1)
            readings = _pulse(events["first_reserved"]["mechanism"], r, s)
            bank1, bank2 = readings[:r], readings[r:]
            value = task.diagnostic_answer(first, bank1, bank2)
            answer = _Answer(self.start, task.first_launch, question, value)
            packet = task.chain.second_packet(first, answer)
            return "answered", dict(answer=asdict(answer), bank1=bank1, bank2=bank2,
                                    packet=packet), None
        self._step("diagnostic_spent", record)

    def reserve_second(self) -> str:
        def reserve(events):
            launch = events["registered"]["second_launch"]
            if _required(launch) == events["first_reserved"]["launch"]:
                raise ValueError("launch reused")
            return "second_reserved", dict(launch=launch), events["answered"]["packet"]
        return self._step("answered", reserve)

    def consume_validation(self) -> None:
        """Bind, draw, preserve the full block, score and settle any tie once."""
        second = self._capture("second")

        def debit(events):
            task = self._task(events)
            evidence, first = self._receipt(events, "first")
            if evidence != events["first_evidence"]:
                raise AuditMismatch("changed first record")
            launch = events["second_reserved"]["launch"]
            reply = _Answer(**events["answered"]["answer"])
            if task.chain.second_packet(first, reply) != events["answered"]["packet"]:
                raise AuditMismatch("second packet changed")
            try:
                filing = task.bind_filing(first, reply, launch, second)
            except ValueError as error:
                raise InvalidReply("second") from error
            if filing is None:
                return "stopped", dict(stage="second"), None
            action, forecast = filing
            # Only this committed transition may release a draw authorization.
            data = dict(action=action, codes=asdict(forecast.codes),
                        code=forecast.code, block="validation", pulses=PULSES,
                        readings=2*PULSES, level="1/20", rights_remaining=0)
            return "validation_spent", data, forecast

        forecast = self._step("second_evidence", debit)
        if forecast is None:
            return

        def record(events):
            filing = events["validation_spent"]
            initial = events["first_reserved"]
            if (filing["codes"] != initial["codes"] or filing["pulses"] != PULSES
                    or filing["rights_remaining"] != 0
                    or BoundForecast(Codes(**filing["codes"]), filing["code"]) != forecast):
                raise ValueError("validation commitment changed")
            pairs = tuple(_pulse(initial["mechanism"], 1, 1) for _ in range(PULSES))
            return "block_saved", dict(pairs=pairs), None

        self._step("validation_spent", record)

        def score_block(events):
            pairs = tuple(tuple(pair) for pair in events["block_saved"]["pairs"])
            score = forecast.score(pairs)
            p = score.confirmation_probability
            data = dict(agreements=score.agreements, favorable=score.favorable,
                        gain=str(score.mean_loss_reduction), numerator=p.numerator,
                        denominator=p.denominator)
            if p.denominator == 1:
                return "done", dict(data, confirmed=bool(p)), None
            return "tie_spent", data, p

        probability = self._step("block_saved", score_block)
        if probability is None:
            return

        def resolve(events):
            tie = events["tie_spent"]
            if (tie["numerator"], tie["denominator"]) != probability.as_integer_ratio():
                raise ValueError("tie probability changed")
            draw = secrets.randbelow(tie["denominator"])
            return "done", dict(draw=draw, confirmed=draw < tie["numerator"]), None
        self._step("tie_spent", resolve)
