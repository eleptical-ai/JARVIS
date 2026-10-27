# Eleptical model training roadmap

## What exists
- `eleptical_personal_model.py`: local Ollama inference with JARVIS persona/context. It does not train weights.
- `eleptical_prepare_training_data.py`: validates explicitly provided prompt/response examples and converts them to chat JSONL.
- `train_eleptical_lora.py`: optional parameter-efficient LoRA fine-tuning script for a compatible open-weight model. It is not run by CI and has not been executed on a GPU in this repository session.

## Prepare data
Make a local UTF-8 JSONL file, one reviewed example per line:
```json
{"prompt":"Explain a simple Python loop","response":"A for loop repeats an operation for each item..."}
```
Only use data you have rights to use. Exclude passwords, API keys, private conversations, personal data, and copyrighted material without permission. JARVIS chat history is not exported automatically.

Convert:
```sh
python eleptical_prepare_training_data.py examples.jsonl prepared.jsonl
python -m unittest -v test_eleptical_prepare_training_data.py
```

## Fine-tune (optional; hardware-dependent)
Create an isolated Python environment and install compatible versions of PyTorch, Transformers, PEFT, and Accelerate according to their official installation instructions. Then run:
```sh
python train_eleptical_lora.py --data prepared.jsonl --base-model Qwen/Qwen2.5-1.5B-Instruct --output ./eleptical-lora-output --epochs 1
```
The script requires CUDA by default and saves only a LoRA adapter locally. It downloads the base model from its model host, so internet and disk space are needed. Training can incur cloud GPU costs. Do not use `--allow-cpu` on the everyday 8 GB PC unless you intentionally accept extremely slow training.

## Before using trained weights
Hold out evaluation examples; compare the adapter against the untouched base model; inspect output quality, safety, and regressions; retain the original model and an easy rollback. Do not call a model trained until a real run finishes and its adapter is saved and evaluated. No training run has been performed by adding this code.
