"""Optional GPU-based LoRA fine-tuning for a Eleptical-compatible open model.

Install dependencies separately on a suitable training machine. This script
never uploads weights or data. It deliberately refuses CPU-only training by
default because full fine-tuning on a typical 8 GB RAM CPU PC is impractical.
"""
import argparse
import json
import os
from pathlib import Path

def load_records(path, tokenizer, max_length):
    records = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            item = json.loads(line)
            messages = item.get("messages")
            if not isinstance(messages, list) or not messages:
                raise ValueError(f"line {line_no} needs a non-empty messages list")
            if any(not isinstance(m, dict) or m.get("role") not in {"user", "assistant", "system"} or not isinstance(m.get("content"), str) for m in messages):
                raise ValueError(f"line {line_no} contains an invalid message")
            text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=False)
            tokens = tokenizer(text, truncation=True, max_length=max_length, add_special_tokens=False)
            records.append({"input_ids": tokens["input_ids"], "attention_mask": tokens["attention_mask"]})
    if not records:
        raise ValueError("no training examples found")
    return records

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="Reviewed JSONL produced by eleptical_prepare_training_data.py")
    parser.add_argument("--base-model", default=os.getenv("JARVIS_TRAIN_BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct"))
    parser.add_argument("--output", default="./eleptical-lora-output")
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--allow-cpu", action="store_true", help="Allow very slow CPU training only when explicitly opted in")
    args = parser.parse_args()

    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments, DataCollatorForLanguageModeling
        from peft import LoraConfig, TaskType, get_peft_model
    except ImportError as exc:
        raise SystemExit("Missing optional training packages. Install torch, transformers, peft, and accelerate in a dedicated environment.") from exc

    if not torch.cuda.is_available() and not args.allow_cpu:
        raise SystemExit("No CUDA GPU detected. For an 8 GB RAM CPU/integrated-graphics PC, training is not recommended. Use a suitable GPU host or explicitly pass --allow-cpu.")
    if args.epochs <= 0 or args.epochs > 10:
        raise SystemExit("--epochs must be greater than 0 and at most 10")
    if args.max_length < 64 or args.max_length > 2048:
        raise SystemExit("--max-length must be between 64 and 2048")

    tokenizer = AutoTokenizer.from_pretrained(args.base_model, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.base_model)
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(
        task_type=TaskType.CAUSAL_LM, r=8, lora_alpha=16, lora_dropout=0.05,
        target_modules="all-linear"
    ))
    dataset = load_records(args.data, tokenizer, args.max_length)

    class Dataset(torch.utils.data.Dataset):
        def __init__(self, rows): self.rows = rows
        def __len__(self): return len(self.rows)
        def __getitem__(self, index): return self.rows[index]

    output = Path(args.output)
    training = TrainingArguments(
        output_dir=str(output), num_train_epochs=args.epochs,
        per_device_train_batch_size=1, gradient_accumulation_steps=8,
        learning_rate=2e-4, logging_steps=5, save_strategy="epoch",
        report_to="none", fp16=bool(torch.cuda.is_available()),
        use_cpu=not torch.cuda.is_available(), remove_unused_columns=False,
    )
    trainer = Trainer(model=model, args=training, train_dataset=Dataset(dataset),
                      data_collator=DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False))
    trainer.train()
    output.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(output)
    tokenizer.save_pretrained(output)
    print(f"Saved LoRA adapter to {output.resolve()}. Evaluate it before using it in production.")

if __name__ == "__main__":
    main()
