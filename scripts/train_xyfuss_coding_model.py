"""Fine-tune a local open-weight causal language model on verified XYFUSS patches.

This script never downloads a base model. Supply a locally available model
directory and an explicitly prepared verified-patch JSONL dataset.
"""
import argparse
import json
from pathlib import Path

import torch
from torch.utils.data import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)


class VerifiedPatchDataset(Dataset):
    def __init__(self, records, tokenizer, max_length):
        self.items = []
        for record in records:
            prompt = (
                "You are XYFUSS, an engineering coding intelligence. "
                "Solve the task by producing only the requested code patch.\n"
                f"Task: {record['instruction']}\n"
                f"Target file: {record['target_file']}\n"
                "Existing code:\n"
                f"{record['input_code']}\n"
                "Replacement patch:\n"
            )
            prompt_ids = tokenizer(
                prompt, add_special_tokens=True, truncation=True,
                max_length=max_length,
            )["input_ids"]
            target_ids = tokenizer(
                record["target_patch"], add_special_tokens=False,
                truncation=True, max_length=max_length,
            )["input_ids"]
            if tokenizer.eos_token_id is not None:
                target_ids = target_ids[: max(0, max_length - len(prompt_ids) - 1)]
                target_ids.append(tokenizer.eos_token_id)
            else:
                target_ids = target_ids[: max(0, max_length - len(prompt_ids))]
            input_ids = (prompt_ids + target_ids)[:max_length]
            labels = ([-100] * min(len(prompt_ids), len(input_ids))
                      + target_ids)[:len(input_ids)]
            if any(label != -100 for label in labels):
                self.items.append((input_ids, labels))

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):
        input_ids, labels = self.items[index]
        return {
            "input_ids": torch.tensor(input_ids, dtype=torch.long),
            "labels": torch.tensor(labels, dtype=torch.long),
            "attention_mask": torch.ones(len(input_ids), dtype=torch.long),
        }


class PatchCollator:
    def __init__(self, pad_token_id):
        self.pad_token_id = pad_token_id

    def __call__(self, features):
        width = max(len(item["input_ids"]) for item in features)
        input_ids, labels, masks = [], [], []
        for item in features:
            missing = width - len(item["input_ids"])
            input_ids.append(torch.cat([
                item["input_ids"],
                torch.full((missing,), self.pad_token_id, dtype=torch.long),
            ]))
            labels.append(torch.cat([
                item["labels"],
                torch.full((missing,), -100, dtype=torch.long),
            ]))
            masks.append(torch.cat([
                item["attention_mask"],
                torch.zeros(missing, dtype=torch.long),
            ]))
        return {
            "input_ids": torch.stack(input_ids),
            "labels": torch.stack(labels),
            "attention_mask": torch.stack(masks),
        }


def load_verified_records(path):
    records = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSONL at line {line_number}.") from error
            verification = item.get("verification", {})
            if not (
                item.get("schema_version") == 1
                and verification.get("success") is True
                and verification.get("problem_resolved") is True
                and verification.get("learnable") is True
            ):
                continue
            required = ("instruction", "target_file", "input_code", "target_patch")
            if all(isinstance(item.get(key), str) and item[key].strip() for key in required):
                records.append(item)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-model", required=True, help="Local path to an open-weight causal language model.")
    parser.add_argument("--dataset", default="data/coding_training/verified_patches.jsonl")
    parser.add_argument("--output", default="models/xyfuss-coding-v1")
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--learning-rate", type=float, default=2e-5)
    parser.add_argument("--max-length", type=int, default=1024)
    parser.add_argument("--eval-ratio", type=float, default=0.1)
    args = parser.parse_args()

    if not 0 < args.eval_ratio < 0.5:
        parser.error("--eval-ratio must be greater than 0 and less than 0.5.")
    records = load_verified_records(args.dataset)
    if len(records) < 10:
        parser.error(f"At least 10 verified examples are required; found {len(records)}.")
    if not Path(args.base_model).is_dir():
        parser.error("--base-model must point to an already downloaded local model directory.")

    split_at = max(1, int(len(records) * (1 - args.eval_ratio)))
    if split_at >= len(records):
        split_at = len(records) - 1

    tokenizer = AutoTokenizer.from_pretrained(args.base_model, local_files_only=True)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token or tokenizer.unk_token
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model, local_files_only=True
    )
    train_data = VerifiedPatchDataset(records[:split_at], tokenizer, args.max_length)
    eval_data = VerifiedPatchDataset(records[split_at:], tokenizer, args.max_length)
    if not train_data or not eval_data:
        parser.error("Training and evaluation splits must both contain usable examples.")

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    training_args = TrainingArguments(
        output_dir=str(output / "checkpoints"),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        logging_strategy="steps",
        logging_steps=5,
        report_to=[],
        use_cpu=not torch.cuda.is_available(),
        save_total_limit=2,
    )
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_data,
        eval_dataset=eval_data,
        data_collator=PatchCollator(tokenizer.pad_token_id),
    )
    base_metrics = trainer.evaluate()
    trainer.train()
    metrics = trainer.evaluate()
    trainer.save_model(str(output / "model"))
    tokenizer.save_pretrained(str(output / "model"))
    manifest = {
        "model_name": "XYFUSS Coding Model",
        "version": "1.0.0",
        "base_model_path": str(Path(args.base_model).resolve()),
        "training_examples": len(train_data),
        "evaluation_examples": len(eval_data),
        "base_model_evaluation_metrics": base_metrics,
        "fine_tuned_evaluation_metrics": metrics,
        "evaluation_loss_improved": (
            metrics.get("eval_loss") is not None
            and base_metrics.get("eval_loss") is not None
            and metrics["eval_loss"] < base_metrics["eval_loss"]
        ),
        "trained_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat(),
        "training_data_policy": "verified_success_problem_resolved_learnable_only",
    }
    (output / "training_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
