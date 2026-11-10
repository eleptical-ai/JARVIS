import unittest

from eleptical_teacher_learning import (
    LearningRecord, MultiTeacherCouncil, Teacher, TeacherAnswer,
    to_distillation_example,
)


class MultiTeacherCouncilTests(unittest.TestCase):
    def test_collects_teachers_without_claiming_truth(self):
        council = MultiTeacherCouncil([
            Teacher("a", "local", lambda prompt: "same answer"),
            Teacher("b", "cloud", lambda prompt: " SAME   ANSWER "),
        ])
        answers = council.consult("Explain photosynthesis")
        result = council.consensus(answers)
        self.assertEqual(len(result["teachers"]), 2)
        self.assertEqual(result["answer"], "same answer")
        self.assertEqual(result["agreement"], 1.0)
        self.assertEqual(result["agreement_type"], "exact_normalized_text")
        self.assertIn("not proof of truth", result["warning"])
        self.assertTrue(all(answer.score == 0.0 for answer in answers))

    def test_conflicting_answers_report_exact_agreement_fraction(self):
        answers = [
            TeacherAnswer("a", "x", "answer one"),
            TeacherAnswer("b", "y", "answer one"),
            TeacherAnswer("c", "z", "answer two"),
        ]
        result = MultiTeacherCouncil.consensus(answers)
        self.assertEqual(result["answer"], "")
        self.assertEqual(result["agreement"], 0.6667)
        self.assertIn("disagree", result["warning"])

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

    def test_secret_prompt_rejected(self):
        council = MultiTeacherCouncil([Teacher("a", "x", lambda _: "ok")])
        with self.assertRaises(ValueError):
            council.consult("api_key=supersecret")

    def test_secret_teacher_answer_is_discarded(self):
        council = MultiTeacherCouncil([
            Teacher("a", "x", lambda _: "access_token=secret-value")
        ])
        answer = council.consult("question")[0]
        self.assertEqual(answer.answer, "")
        self.assertIn("secret", answer.error)

    def test_answer_size_is_bounded_and_not_scored(self):
        council = MultiTeacherCouncil(
            [Teacher("a", "x", lambda _: "abcdef")], max_answer_chars=3
        )
        answer = council.consult("question")[0]
        self.assertEqual(answer.answer, "abc")
        self.assertEqual(answer.score, 0.0)

    def test_teacher_count_is_bounded_without_exhausting_iterable(self):
        consumed = []

        def teacher_stream():
            for index in range(1000):
                consumed.append(index)
                yield Teacher(str(index), "x", lambda _: "ok")

        with self.assertRaises(ValueError):
            MultiTeacherCouncil(teacher_stream(), max_teachers=2)
        self.assertEqual(consumed, [0, 1, 2])

    def test_teacher_weights_must_be_finite(self):
        with self.assertRaises(ValueError):
            MultiTeacherCouncil([Teacher("a", "x", lambda _: "ok", weight=float("inf"))])

    def valid_record(self, **changes):
        values = {
            "prompt": "question",
            "response": "answer",
            "teacher": "teacher-a",
            "provider": "provider-a",
            "provenance": "source:benchmark:item-001",
            "license_id": "MIT",
            "safety_reviewed": True,
            "user_approved": True,
            "training_permission": True,
        }
        values.update(changes)
        return LearningRecord(**values)

    def test_valid_reviewed_training_record_is_exported(self):
        result = to_distillation_example(self.valid_record())
        self.assertEqual(result["response"], "answer")
        self.assertEqual(result["license"], "mit")
        self.assertIs(result["training_permission"], True)

    def test_generic_approved_label_is_not_a_license(self):
        with self.assertRaisesRegex(ValueError, "License identifier"):
            to_distillation_example(self.valid_record(license_id="approved"))

    def test_explicit_training_permission_is_required(self):
        with self.assertRaisesRegex(ValueError, "permission"):
            to_distillation_example(self.valid_record(training_permission=False))

    def test_safety_review_and_user_approval_are_required(self):
        with self.assertRaises(ValueError):
            to_distillation_example(self.valid_record(safety_reviewed=False))
        with self.assertRaises(ValueError):
            to_distillation_example(self.valid_record(user_approved=False))

    def test_email_and_phone_personal_data_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "personal data"):
            to_distillation_example(self.valid_record(prompt="contact me at user@example.org"))
        with self.assertRaisesRegex(ValueError, "personal data"):
            to_distillation_example(self.valid_record(response="call 123-456-7890"))

    def test_missing_provenance_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "provenance"):
            to_distillation_example(self.valid_record(provenance=""))

    def test_secret_in_training_record_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "secret"):
            to_distillation_example(self.valid_record(response="api_key=private-value"))


if __name__ == "__main__":
    unittest.main()
