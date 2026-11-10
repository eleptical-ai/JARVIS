import unittest

from eleptical_teacher_learning import (
    LearningRecord, MultiTeacherCouncil, Teacher, to_distillation_example,
)


class MultiTeacherCouncilTests(unittest.TestCase):
    def test_collects_multiple_teachers(self):
        council = MultiTeacherCouncil([
            Teacher("a", "local", lambda prompt: "same answer"),
            Teacher("b", "cloud", lambda prompt: "same answer"),
        ])
        answers = council.consult("Explain photosynthesis")
        result = council.consensus(answers)
        self.assertEqual(len(result["teachers"]), 2)
        self.assertEqual(result["answer"], "same answer")
        self.assertIsNone(result["warning"])

    def test_provider_failure_is_isolated(self):
        def broken(_):
            raise RuntimeError("offline")
        council = MultiTeacherCouncil([
            Teacher("broken", "x", broken),
            Teacher("ok", "y", lambda _: "working"),
        ])
        answers = council.consult("test")
        self.assertEqual(len(answers), 2)
        self.assertEqual(answers[0].error, "RuntimeError")
        self.assertEqual(answers[1].answer, "working")

    def test_disagreement_is_reported_not_hidden(self):
        answers = [
            # Use council-generated answers to exercise the public result shape.
            *MultiTeacherCouncil([
                Teacher("a", "x", lambda _: "answer one"),
                Teacher("b", "y", lambda _: "answer two"),
            ]).consult("question")
        ]
        result = MultiTeacherCouncil.consensus(answers)
        self.assertEqual(result["answer"], "")
        self.assertIsNotNone(result["warning"])

    def test_secret_prompt_rejected(self):
        council = MultiTeacherCouncil([Teacher("a", "x", lambda _: "ok")])
        with self.assertRaises(ValueError):
            council.consult("api_key=supersecret")

    def test_distillation_requires_approval_and_license(self):
        record = LearningRecord(
            "question", "answer", "teacher-a", "provider-a",
            "public benchmark item", "approved", True, True)
        self.assertEqual(to_distillation_example(record)["response"], "answer")
        unapproved = LearningRecord(
            "question", "answer", "teacher-a", "provider-a",
            "public benchmark item", "approved", True, False)
        with self.assertRaises(ValueError):
            to_distillation_example(unapproved)

    def test_unknown_license_rejected(self):
        record = LearningRecord(
            "question", "answer", "teacher-a", "provider-a",
            "source", "unknown-license", True, True)
        with self.assertRaises(ValueError):
            to_distillation_example(record)


if __name__ == "__main__":
    unittest.main()
