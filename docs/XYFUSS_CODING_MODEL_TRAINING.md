# XYFUSS Coding Model Training

## What this builds

XYFUSS can collect verified patch episodes, prepare a training corpus, and
fine-tune a local open-weight causal language model into a versioned
XYFUSS-specific coding checkpoint. The resulting weights and training
manifest belong to the XYFUSS deployment.

This is fine-tuning, not training a foundation model from random weights.
A genuinely capable model still depends on the quality and size of the
base model, the verified corpus, evaluation results, and suitable compute.

## Data trust rules

The runtime records a coding example only when all three independent
evidence flags are true: `success`, `problem_resolved`, and `learnable`.
The recorder also bounds field sizes and rejects common secret patterns.
Review the corpus before training; do not put private code, credentials,
personal data, or licensed material into it without authorization.

Default corpus: `data/coding_training/verified_patches.jsonl`.
Override with `XYFUSS_CODING_DATASET_PATH`.

## Install optional training tools

Keep the core XYFUSS runtime lightweight. Install training dependencies
separately in a dedicated environment:

```bash
python -m pip install -r requirements-coding-training.txt
```

Place an open-weight causal language model that you are permitted to use
on local storage. The training script intentionally does not download
models or contact a model hub.

## Collect verified examples

Examples are recorded automatically after approved coding work passes
compilation, project tests, and evidence evaluation. Inspect and curate
the JSONL file before training. At least 10 eligible examples are required
for a smoke-sized run; that is not enough to establish production quality.

## Fine-tune

```bash
python scripts/train_xyfuss_coding_model.py \
  --base-model /path/to/local/base-model \
  --dataset data/coding_training/verified_patches.jsonl \
  --output models/xyfuss-coding-v1 \
  --epochs 1
```

The output includes the fine-tuned model, tokenizer, checkpoints, and
`training_manifest.json` with the held-out evaluation metrics.

## Before using a trained checkpoint

1. Review the training corpus and its licenses.
2. Compare held-out evaluation loss against the unchanged base model.
3. Run a separate coding benchmark with tasks never used for training.
4. Require compilation, tests, security checks, and human approval for
   every generated patch.
5. Keep the previous model version so a poor checkpoint can be rolled back.

A training run completing successfully does not prove the model is useful.
Do not make a trained checkpoint the active production provider until it
passes independent evaluation and a separately reviewed integration.
