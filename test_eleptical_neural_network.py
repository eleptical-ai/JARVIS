"""Unit tests for the dependency-free ELEPTICAL MLP."""
import json
import tempfile
import unittest
from pathlib import Path

from eleptical_neural_network import ElepticalMLP, NeuralNetworkError, MAX_EPOCHS


class NeuralNetworkTests(unittest.TestCase):
    def make_data(self):
        return [[-1.0, -1.0], [-0.8, -1.2], [1.0, 1.0], [0.8, 1.2]], [0, 0, 1, 1]

    def test_trains_and_predicts_separable_classes(self):
        x, y = self.make_data()
        model = ElepticalMLP(2, [8], 2, seed=3)
        report = model.train(x, y, epochs=180, learning_rate=0.08)
        self.assertEqual(report["samples"], 4)
        self.assertGreaterEqual(model.evaluate(x, y)["accuracy"], 0.99)

    def test_probabilities_are_normalized(self):
        model = ElepticalMLP(2, [4], 3)
        probs = model.predict_proba([0.1, 0.2])
        self.assertAlmostEqual(sum(probs), 1.0)
        self.assertTrue(all(0.0 <= p <= 1.0 for p in probs))

    def test_save_load_round_trip(self):
        x, y = self.make_data()
        model = ElepticalMLP(2, [5], 2)
        model.train(x, y, epochs=5)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            digest = model.save(path)
            loaded = ElepticalMLP.load(path)
            self.assertEqual(loaded.predict(x[0]), model.predict(x[0]))
            self.assertEqual(loaded.save(Path(tmp) / "copy.json"), digest)

    def test_tampered_checkpoint_rejected(self):
        model = ElepticalMLP(2, [3], 2)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            model.save(path)
            envelope = json.loads(path.read_text())
            envelope["payload"]["weights"][0][0][0] += 1
            path.write_text(json.dumps(envelope))
            with self.assertRaises(NeuralNetworkError):
                ElepticalMLP.load(path)

    def test_invalid_shapes_nonfinite_and_labels_rejected(self):
        with self.assertRaises(NeuralNetworkError):
            ElepticalMLP(0, [4], 2)
        model = ElepticalMLP(2, [4], 2)
        for args in (([[1.0]], [0]), ([[float("nan"), 1.0]], [0]), ([[1.0, 2.0]], [3])):
            with self.assertRaises(NeuralNetworkError):
                model.train(*args, epochs=1)

    def test_training_limits_rejected(self):
        model = ElepticalMLP(2, [4], 2)
        with self.assertRaises(NeuralNetworkError):
            model.train([[0, 1]], [0], epochs=MAX_EPOCHS + 1)


if __name__ == "__main__":
    unittest.main()
