# ELEPTICAL Neural Network Engine

## What is included
- A pure-Python, dependency-free multilayer perceptron (MLP).
- Fully connected hidden layers with tanh activation and a softmax classifier head.
- Supervised training using backpropagation and cross-entropy loss.
- Prediction probabilities, accuracy/cross-entropy evaluation, and SHA-256-verified JSON checkpoints.
- Bounded layer sizes, data sizes, epochs, learning rates, finite-number validation, and deterministic initialization.

## Quick start
```python
from eleptical_neural_network import ElepticalMLP

model = ElepticalMLP(input_size=2, hidden_sizes=[8], class_count=2, seed=7)
report = model.train(
    samples=[[-1.0, -1.0], [-0.8, -1.2], [1.0, 1.0], [0.8, 1.2]],
    labels=[0, 0, 1, 1],
    epochs=180,
    learning_rate=0.08,
)
print(report)
print(model.predict_proba([0.2, 0.3]))
model.save("models/example.json")
restored = ElepticalMLP.load("models/example.json")
```

## Safety and data governance
- Training is explicit: importing Drive files or satellite records never starts training.
- Only use data with documented ownership, consent, privacy clearance, and compatible licenses.
- Checkpoints contain model parameters; keep them private if trained on sensitive material.
- This module performs no network requests, shell commands, automatic downloads, or remote execution.
- Checkpoint hashes detect accidental/tampered payload changes; they are not a digital signature or proof of trusted origin.

## Resource profile and limitations
- Uses only the Python standard library; no GPU, NumPy, PyTorch, cloud account, or paid API is required.
- Intended for small tabular/classification experiments and CPU-based tests, not large language-model training.
- It does not connect itself to the JARVIS chat router or satellite catalogue yet. A separate, measured adapter is required before production routing.
- This is a conventional neural-network implementation, not AGI or Super General Intelligence.

## Tests
```bash
python -m py_compile eleptical_neural_network.py test_eleptical_neural_network.py
python -m unittest -v test_eleptical_neural_network
```
