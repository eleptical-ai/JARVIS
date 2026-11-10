"""Safe multi-teacher orchestration and distillation-data gate for Eleptical.

This module does not copy model weights or claim to train a foundation model.
It coordinates explicitly configured teacher callables and only exports reviewed,
licensed, user-approved examples for a later training job.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from typing import Callable, Iterable, Optional
import re


@dataclass(frozen=True)
class Teacher:
    name: str
    provider: str
    call: Callable[[str], str]
    enabled: bool = True
    weight: float = 1.0


@dataclass(frozen=True)
class TeacherAnswer:
    teacher: str
    provider: str
    answer: str
    score: float
    error: Optional[str] = None


@dataclass(frozen=True)
class LearningRecord:
    prompt: str
    response: str
    teacher: str
    provider: str
    provenance: str
    license_id: str
    safety_reviewed: bool
    user_approved: bool


_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|password|secret)\\s*[:=]\\s*[^\\s,;]+"),
    re.compile(r"(?i)-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)


def _clean(value: str, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    value = value.strip()
    if len(value) > limit:
        value = value[:limit]
    return value


def _contains_secret(value: str) -> bool:
    return any(pattern.search(value) for pattern in _SECRET_PATTERNS)


class MultiTeacherCouncil:
    """Queries enabled teachers independently; failures never abort the council."""

    def __init__(self, teachers: Iterable[Teacher], max_prompt_chars: int = 12000,
                 max_answer_chars: int = 20000) -> None:
        self.teachers = tuple(t for t in teachers if t.enabled and t.weight > 0)
        self.max_prompt_chars = max_prompt_chars
        self.max_answer_chars = max_answer_chars

    def consult(self, prompt: str) -> list[TeacherAnswer]:
        prompt = _clean(prompt, self.max_prompt_chars)
        if not prompt or _contains_secret(prompt):
            raise ValueError("Prompt is empty or appears to contain a secret.")
        answers: list[TeacherAnswer] = []
        for teacher in self.teachers:
            try:
                answer = _clean(teacher.call(prompt), self.max_answer_chars)
                if not answer or _contains_secret(answer):
                    answers.append(TeacherAnswer(
                        teacher.name, teacher.provider, "", 0.0,
                        "empty response or possible secret detected"))
                    continue
                # A transparent heuristic, not a factuality guarantee.
                score = min(1.0, (len(answer) / 1200.0) + 0.25) * teacher.weight
                answers.append(TeacherAnswer(
                    teacher.name, teacher.provider, answer, round(score, 4)))
            except Exception as exc:  # provider outages are isolated
                answers.append(TeacherAnswer(
                    teacher.name, teacher.provider, "", 0.0,
                    type(exc).__name__))
        return answers

    @staticmethod
    def consensus(answers: Iterable[TeacherAnswer]) -> dict:
        usable = [a for a in answers if a.answer and a.error is None]
        if not usable:
            return {"answer": "", "teachers": [], "agreement": 0.0,
                    "warning": "No teacher returned a usable answer."}
        # Do not silently blend conflicting claims: surface each teacher answer.
        fingerprints = {sha256(a.answer.casefold().encode()).hexdigest()
                        for a in usable}
        ranked = sorted(usable, key=lambda a: a.score, reverse=True)
        return {
            "answer": ranked[0].answer if len(fingerprints) == 1 else "",
            "teachers": [{"name": a.teacher, "provider": a.provider,
                          "score": a.score, "answer": a.answer}
                         for a in ranked],
            "agreement": round(1.0 / len(fingerprints), 4),
            "warning": (None if len(fingerprints) == 1 else
                        "Teachers disagree; verify claims before using them."),
        }


def to_distillation_example(record: LearningRecord) -> dict:
    """Return one training row only after explicit provenance/license/review gates."""
    prompt = _clean(record.prompt, 12000)
    response = _clean(record.response, 20000)
    if not prompt or not response:
        raise ValueError("Prompt and response are required.")
    if _contains_secret(prompt) or _contains_secret(response):
        raise ValueError("Potential secret detected; record rejected.")
    if not record.teacher.strip() or not record.provider.strip():
        raise ValueError("Teacher and provider identity are required.")
    if not record.provenance.strip() or not record.license_id.strip():
        raise ValueError("Provenance and license are required.")
    if record.license_id.lower() not in {"approved", "public-domain", "cc-by-4.0",
                                         "apache-2.0", "mit", "bsd-3-clause"}:
        raise ValueError("License is not on the explicit allow-list.")
    if not record.safety_reviewed or not record.user_approved:
        raise ValueError("Safety review and explicit user approval are required.")
    return {
        "prompt": prompt,
        "response": response,
        "provenance": record.provenance,
        "license": record.license_id,
        "teacher": record.teacher,
        "provider": record.provider,
    }
