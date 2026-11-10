"""Safe multi-teacher orchestration and distillation-data gate for Eleptical.

Teacher agreement is descriptive only: it is not evidence of factual correctness.
No model output is eligible for training without explicit permission and review.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional
import math
import re


@dataclass(frozen=True)
class Teacher:
    name: str
    provider: str
    call: Callable[[str], str]
    enabled: bool = True
    # Retained for caller compatibility; it is not a quality or truth score.
    weight: float = 1.0


@dataclass(frozen=True)
class TeacherAnswer:
    teacher: str
    provider: str
    answer: str
    # Deprecated compatibility field. Always zero; no quality score is inferred.
    score: float = 0.0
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
    # Must be backed by the source's actual terms, not merely its SPDX identifier.
    training_permission: bool = False


_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*\S+"),
    re.compile(r"(?i)authorization\s*[:=]\s*bearer\s+\S+"),
    re.compile(r"(?i)-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)
_EMAIL_PATTERN = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
_PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d().\s-]{7,}\d)(?!\w)")
_ALLOWED_TRAINING_LICENSES = {
    "cc0-1.0",
    "cc-by-4.0",
    "apache-2.0",
    "mit",
    "bsd-3-clause",
    "unlicense",
}


def _clean(value: str, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()[:limit]


def _contains_secret(value: str) -> bool:
    return any(pattern.search(value) for pattern in _SECRET_PATTERNS)


def _contains_personal_data(value: str) -> bool:
    return bool(_EMAIL_PATTERN.search(value) or _PHONE_PATTERN.search(value))


class MultiTeacherCouncil:
    """Queries a bounded set of explicit adapters and isolates provider failures."""

    def __init__(
        self,
        teachers: Iterable[Teacher],
        max_prompt_chars: int = 12000,
        max_answer_chars: int = 20000,
        max_teachers: int = 5,
    ) -> None:
        if min(max_prompt_chars, max_answer_chars, max_teachers) < 1:
            raise ValueError("All council limits must be positive.")
        configured: list[Teacher] = []
        for teacher in teachers:
            if len(configured) >= max_teachers:
                raise ValueError("Teacher count exceeds the configured council limit.")
            configured.append(teacher)
        active: list[Teacher] = []
        for teacher in configured:
            if not callable(teacher.call):
                raise ValueError("Each teacher must provide a callable adapter.")
            if not math.isfinite(teacher.weight):
                raise ValueError("Teacher weight must be finite.")
            if teacher.enabled and teacher.weight > 0:
                if not teacher.name.strip() or not teacher.provider.strip():
                    raise ValueError("Teacher and provider names are required.")
                active.append(teacher)
        self.teachers = tuple(active)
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
                        teacher.name, teacher.provider, "",
                        error="empty response or possible secret detected"))
                    continue
                answers.append(TeacherAnswer(
                    teacher.name, teacher.provider, answer))
            except Exception as exc:  # provider outages are isolated
                answers.append(TeacherAnswer(
                    teacher.name, teacher.provider, "",
                    error=type(exc).__name__))
        return answers

    @staticmethod
    def consensus(answers: Iterable[TeacherAnswer]) -> dict:
        """Report exact-text agreement; never rank answers or infer truth."""
        usable = [a for a in answers if a.answer and a.error is None]
        if not usable:
            return {
                "answer": "",
                "teachers": [],
                "agreement": 0.0,
                "agreement_type": "exact_normalized_text",
                "warning": "No teacher returned a usable answer.",
            }

        groups: dict[str, list[TeacherAnswer]] = {}
        for answer in usable:
            normalized = " ".join(answer.answer.casefold().split())
            groups.setdefault(normalized, []).append(answer)
        largest_group = max(len(group) for group in groups.values())
        unanimous = len(groups) == 1
        return {
            "answer": usable[0].answer if unanimous else "",
            "teachers": [
                {"name": a.teacher, "provider": a.provider, "answer": a.answer}
                for a in usable
            ],
            "agreement": round(largest_group / len(usable), 4),
            "agreement_type": "exact_normalized_text",
            "warning": (
                "Agreement is not proof of truth; independently verify factual claims."
                if unanimous else
                "Teachers disagree; verify claims against trusted sources."
            ),
        }


def to_distillation_example(record: LearningRecord) -> dict:
    """Export one row only after source-rights, safety, privacy and approval gates."""
    prompt = _clean(record.prompt, 12000)
    response = _clean(record.response, 20000)
    provenance = _clean(record.provenance, 2048)
    license_id = _clean(record.license_id, 64).lower()
    if not prompt or not response:
        raise ValueError("Prompt and response are required.")
    if _contains_secret(prompt) or _contains_secret(response):
        raise ValueError("Potential secret detected; record rejected.")
    if _contains_personal_data(prompt) or _contains_personal_data(response):
        raise ValueError("Potential personal data detected; record rejected.")
    if not record.teacher.strip() or not record.provider.strip():
        raise ValueError("Teacher and provider identity are required.")
    if not provenance:
        raise ValueError("Source provenance is required.")
    if license_id not in _ALLOWED_TRAINING_LICENSES:
        raise ValueError("License identifier is not on the training allow-list.")
    if record.training_permission is not True:
        raise ValueError("Explicit permission for training/distillation is required.")
    if record.safety_reviewed is not True or record.user_approved is not True:
        raise ValueError("Safety review and explicit user approval are required.")
    return {
        "prompt": prompt,
        "response": response,
        "provenance": provenance,
        "license": license_id,
        "teacher": record.teacher,
        "provider": record.provider,
        "training_permission": True,
    }
