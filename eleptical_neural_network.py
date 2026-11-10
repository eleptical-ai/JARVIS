"""Small, dependency-free neural network primitives for ELEPTICAL.

A bounded multilayer perceptron for supervised classification. This is a
research/learning component, not AGI. It performs no network, shell, or
background activity and never trains automatically on imported private data.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import random
from pathlib import Path
from typing import Sequence

MAX_SAMPLES = 10_000
MAX_FEATURES = 128
MAX_CLASSES = 64
MAX_HIDDEN_UNITS = 128
MAX_EPOCHS = 5_000
FORMAT_VERSION = 1


class NeuralNetworkError(ValueError):
    """Raised for invalid model configuration, data, or checkpoints."""


def _finite_vector(values: Sequence[float], expected: int, name: str) -> list[float]:
    if not isinstance(values, (list, tuple)) or len(values) != expected:
        raise NeuralNetworkError(f"{name} must contain exactly {expected} values")
    result = [float(v) for v in values]
    if not all(math.isfinite(v) for v in result):
        raise NeuralNetworkError(f"{name} must contain only finite numbers")
    return result


class ElepticalMLP:
    """Fully-connected tanh/softmax classifier trained with backpropagation."""

    def __init__(self, input_size: int, hidden_sizes: Sequence[int], class_count: int,
                 *, seed: int = 7):
        if not isinstance(input_size, int) or not 1 <= input_size <= MAX_FEATURES:
            raise NeuralNetworkError("input_size is outside the supported range")
        if not isinstance(hidden_sizes, (list, tuple)) or not 1 <= len(hidden_sizes) <= 3:
            raise NeuralNetworkError("provide one to three hidden layers")
        if any(not isinstance(n, int) or not 1 <= n <= MAX_HIDDEN_UNITS for n in hidden_sizes):
            raise NeuralNetworkError("hidden layer size is outside the supported range")
        if not isinstance(class_count, int) or not 2 <= class_count <= MAX_CLASSES:
            raise NeuralNetworkError("class_count is outside the supported range")
        if not isinstance(seed, int):
            raise NeuralNetworkError("seed must be an integer")
        self.input_size = input_size
        self.hidden_sizes = list(hidden_sizes)
        self.class_count = class_count
        self.seed = seed
        self._rng = random.Random(seed)
        sizes = [input_size, *self.hidden_sizes, class_count]
        self.weights = []
        self.biases = []
        for fan_in, fan_out in zip(sizes, sizes[1:]):
            limit = math.sqrt(6.0 / (fan_in + fan_out))
            self.weights.append([[self._rng.uniform(-limit, limit) for _ in range(fan_in)]
                                 for _ in range(fan_out)])
            self.biases.append([0.0] * fan_out)
        self.trained_epochs = 0

    def _forward(self, features: Sequence[float]):
        activation = _finite_vector(features, self.input_size, "features")
        activations = [activation]
        for layer_index, (matrix, bias) in enumerate(zip(self.weights, self.biases)):
            values = [sum(w * x for w, x in zip(row, activation)) + b
                      for row, b in zip(matrix, bias)]
            if layer_index == len(self.weights) - 1:
                peak = max(values)
                exps = [math.exp(max(-700.0, v - peak)) for v in values]
                total = sum(exps)
                activation = [v / total for v in exps]
            else:
                activation = [math.tanh(v) for v in values]
            activations.append(activation)
        return activations

    def predict_proba(self, features: Sequence[float]) -> list[float]:
        return list(self._forward(features)[-1])

    def predict(self, features: Sequence[float]) -> int:
        probabilities = self.predict_proba(features)
        return max(range(self.class_count), key=probabilities.__getitem__)

    def train(self, samples: Sequence[Sequence[float]], labels: Sequence[int], *,
              epochs: int = 100, learning_rate: float = 0.05) -> dict:
        if not isinstance(samples, (list, tuple)) or not 1 <= len(samples) <= MAX_SAMPLES:
            raise NeuralNetworkError("sample count is outside the supported range")
        if not isinstance(labels, (list, tuple)) or len(samples) != len(labels):
            raise NeuralNetworkError("samples and labels must have equal non-zero length")
        if not isinstance(epochs, int) or not 1 <= epochs <= MAX_EPOCHS:
            raise NeuralNetworkError("epochs is outside the supported range")
        if not math.isfinite(learning_rate) or not 0.000001 <= learning_rate <= 1.0:
            raise NeuralNetworkError("learning_rate must be between 0.000001 and 1.0")
        clean_x = [_finite_vector(row, self.input_size, "sample") for row in samples]
        clean_y = []
        for label in labels:
            if not isinstance(label, int) or not 0 <= label < self.class_count:
                raise NeuralNetworkError("label is outside the configured class range")
            clean_y.append(label)

        losses = []
        for _ in range(epochs):
            total_loss = 0.0
            order = list(range(len(clean_x)))
            self._rng.shuffle(order)
            for sample_index in order:
                activations = self._forward(clean_x[sample_index])
                target = clean_y[sample_index]
                probs = activations[-1]
                total_loss -= math.log(max(probs[target], 1e-15))
                deltas = [probs[:]]
                deltas[0][target] -= 1.0
                for layer_index in range(len(self.weights) - 2, -1, -1):
                    next_weights = self.weights[layer_index + 1]
                    next_delta = deltas[0]
                    hidden = activations[layer_index + 1]
                    current = []
                    for unit_index, value in enumerate(hidden):
                        propagated = sum(next_weights[k][unit_index] * next_delta[k]
                                          for k in range(len(next_delta)))
                        current.append(propagated * (1.0 - value * value))
                    deltas.insert(0, current)
                for layer_index, delta in enumerate(deltas):
                    previous = activations[layer_index]
                    for unit_index, error in enumerate(delta):
                        self.biases[layer_index][unit_index] -= learning_rate * error
                        row = self.weights[layer_index][unit_index]
                        for feature_index, value in enumerate(previous):
                            row[feature_index] -= learning_rate * error * value
            losses.append(total_loss / len(clean_x))
            self.trained_epochs += 1
        return {"epochs": epochs, "total_trained_epochs": self.trained_epochs,
                "final_loss": losses[-1], "samples": len(clean_x)}

    def evaluate(self, samples: Sequence[Sequence[float]], labels: Sequence[int]) -> dict:
        if not isinstance(samples, (list, tuple)) or not 1 <= len(samples) <= MAX_SAMPLES:
            raise NeuralNetworkError("evaluation sample count is outside the supported range")
        if not isinstance(labels, (list, tuple)) or len(samples) != len(labels):
            raise NeuralNetworkError("samples and labels must have equal non-zero length")
        correct, loss = 0, 0.0
        for row, label in zip(samples, labels):
            if not isinstance(label, int) or not 0 <= label < self.class_count:
                raise NeuralNetworkError("label is outside the configured class range")
            probabilities = self.predict_proba(row)
            correct += int(max(range(self.class_count), key=probabilities.__getitem__) == label)
            loss -= math.log(max(probabilities[label], 1e-15))
        return {"samples": len(samples), "accuracy": correct / len(samples),
                "cross_entropy": loss / len(samples)}

    def _payload(self) -> dict:
        return {"format_version": FORMAT_VERSION, "input_size": self.input_size,
                "hidden_sizes": self.hidden_sizes, "class_count": self.class_count,
                "seed": self.seed, "weights": self.weights, "biases": self.biases,
                "trained_epochs": self.trained_epochs}

    def save(self, path: str | Path) -> str:
        payload = self._payload()
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        envelope = json.dumps({"payload": payload, "sha256": digest}, sort_keys=True,
                              separators=(",", ":"), allow_nan=False)
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(envelope + "\n", encoding="utf-8")
        return digest

    @classmethod
    def load(cls, path: str | Path) -> "ElepticalMLP":
        try:
            envelope = json.loads(Path(path).read_text(encoding="utf-8"))
            payload = envelope["payload"]
            canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
            digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if not hmac.compare_digest(digest, envelope["sha256"]):
                raise NeuralNetworkError("checkpoint SHA-256 verification failed")
            if payload.get("format_version") != FORMAT_VERSION:
                raise NeuralNetworkError("unsupported checkpoint format")
            model = cls(payload["input_size"], payload["hidden_sizes"],
                        payload["class_count"], seed=payload["seed"])
            if len(payload["weights"]) != len(model.weights) or len(payload["biases"]) != len(model.biases):
                raise NeuralNetworkError("checkpoint layer count mismatch")
            for i, (matrix, bias) in enumerate(zip(payload["weights"], payload["biases"])):
                if len(matrix) != len(model.weights[i]) or len(bias) != len(model.biases[i]):
                    raise NeuralNetworkError("checkpoint layer shape mismatch")
                for row, expected in zip(matrix, model.weights[i]):
                    _finite_vector(row, len(expected), "checkpoint weights")
                _finite_vector(bias, len(model.biases[i]), "checkpoint biases")
            model.weights = payload["weights"]
            model.biases = payload["biases"]
            model.trained_epochs = int(payload["trained_epochs"])
            if model.trained_epochs < 0:
                raise NeuralNetworkError("invalid trained epoch count")
            return model
        except NeuralNetworkError:
            raise
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise NeuralNetworkError("invalid or unreadable model checkpoint") from exc
