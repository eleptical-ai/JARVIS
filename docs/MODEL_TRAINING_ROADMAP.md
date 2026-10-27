# JARVIS model training roadmap

## Current status
The local personal-model adapter is an inference wrapper around an existing model. This repository does not contain a foundation model trained from scratch. The training-data utility in this branch validates explicitly supplied JSONL examples and converts them to chat-message format; it does not train weights.

## Data format
Create a local UTF-8 JSONL file with one reviewed example per line:
```json
{"prompt":"Explain a simple Python loop","response":"A for loop repeats an operation for each item..."}
```
Only use examples you have rights to use and that do not contain passwords, API keys, private conversations, personal data, or copyrighted material without permission. Do not export JARVIS chat history automatically.

## Validate/convert
```sh
python jarvis_prepare_training_data.py examples.jsonl prepared.jsonl
python -m unittest -v test_jarvis_prepare_training_data.py
```

## Actual fine-tuning (future, separate hardware-dependent stage)
For an 8 GB RAM CPU/integrated-graphics machine, training even a small language model may be extremely slow or infeasible. The practical route is to curate a small high-quality dataset locally, then use a supported parameter-efficient fine-tuning workflow (for example LoRA/QLoRA) on suitable rented or dedicated GPU hardware if available. That can incur costs. Evaluate on held-out examples, compare against the untouched base model, and keep rollback capability. Do not call the model “trained” until a training run completes and its resulting adapter/weights are saved and evaluated.
