"""
Train MuRIL-based NER model for doctor/hospital/city name extraction.
Uses the BIO-tagged data from generate_ner_data.py

Requirements (install in venv):
  pip install transformers datasets seqeval torch accelerate

Usage:
  source venv/bin/activate
  python generate_ner_data.py  # First generate data
  python train_ner.py          # Then train
"""

import json
import torch
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForTokenClassification,
    TrainingArguments,
    Trainer,
    DataCollatorForTokenClassification
)
from seqeval.metrics import classification_report, f1_score
import numpy as np

# Configuration
MODEL_NAME = "google/muril-base-cased"  # Best for Hindi/Hinglish
OUTPUT_DIR = "./ner_model"
MAX_LENGTH = 64
BATCH_SIZE = 8
EPOCHS = 5
LEARNING_RATE = 2e-5

# NER Labels
LABELS = ["O", "B-DOCTOR", "I-DOCTOR", "B-HOSPITAL", "I-HOSPITAL", "B-CITY", "I-CITY"]
label2id = {label: i for i, label in enumerate(LABELS)}
id2label = {i: label for i, label in enumerate(LABELS)}


def load_ner_data(filepath="ner_train.json"):
    """Load NER data from JSON format."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Convert string labels to IDs
    for item in data:
        item["ner_tags"] = [label2id.get(tag, 0) for tag in item["ner_tags"]]
    
    return data


def tokenize_and_align_labels(examples, tokenizer):
    """
    Tokenize and align labels for subword tokenization.
    When a word is split into subwords, only the first subword gets the label.
    """
    tokenized = tokenizer(
        examples["tokens"],
        truncation=True,
        padding="max_length",
        max_length=MAX_LENGTH,
        is_split_into_words=True
    )
    
    labels = []
    for i, label in enumerate(examples["ner_tags"]):
        word_ids = tokenized.word_ids(batch_index=i)
        label_ids = []
        previous_word_idx = None
        
        for word_idx in word_ids:
            if word_idx is None:
                label_ids.append(-100)  # Special tokens
            elif word_idx != previous_word_idx:
                label_ids.append(label[word_idx] if word_idx < len(label) else 0)
            else:
                label_ids.append(-100)  # Subsequent subwords
            previous_word_idx = word_idx
        
        labels.append(label_ids)
    
    tokenized["labels"] = labels
    return tokenized


def compute_metrics(eval_pred):
    """Compute seqeval metrics for NER."""
    predictions, labels = eval_pred
    predictions = np.argmax(predictions, axis=2)
    
    # Remove padding and convert to label strings
    true_labels = []
    true_predictions = []
    
    for prediction, label in zip(predictions, labels):
        true_label = []
        true_pred = []
        for p, l in zip(prediction, label):
            if l != -100:
                true_label.append(id2label[l])
                true_pred.append(id2label[p])
        true_labels.append(true_label)
        true_predictions.append(true_pred)
    
    return {
        "f1": f1_score(true_labels, true_predictions),
    }


def main():
    print("=" * 50)
    print("MuRIL NER Training for Doctor/Hospital Extraction")
    print("=" * 50)
    
    # Load data
    print("\n1. Loading NER data...")
    data = load_ner_data()
    print(f"   Loaded {len(data)} sentences")
    
    # Split train/validation
    from sklearn.model_selection import train_test_split
    train_data, valid_data = train_test_split(data, test_size=0.2, random_state=42)
    
    train_dataset = Dataset.from_list(train_data)
    valid_dataset = Dataset.from_list(valid_data)
    
    # Load tokenizer
    print(f"\n2. Loading tokenizer: {MODEL_NAME}")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    
    # Tokenize
    print("\n3. Tokenizing datasets...")
    train_dataset = train_dataset.map(
        lambda x: tokenize_and_align_labels(x, tokenizer),
        batched=True,
        remove_columns=["tokens", "ner_tags"]
    )
    valid_dataset = valid_dataset.map(
        lambda x: tokenize_and_align_labels(x, tokenizer),
        batched=True,
        remove_columns=["tokens", "ner_tags"]
    )
    
    # Load model
    print(f"\n4. Loading model: {MODEL_NAME}")
    model = AutoModelForTokenClassification.from_pretrained(
        MODEL_NAME,
        num_labels=len(LABELS),
        id2label=id2label,
        label2id=label2id
    )
    
    # Data collator
    data_collator = DataCollatorForTokenClassification(tokenizer=tokenizer)
    
    # Training arguments
    training_args = TrainingArguments(
        output_dir=OUTPUT_DIR,
        num_train_epochs=EPOCHS,
        per_device_train_batch_size=BATCH_SIZE,
        per_device_eval_batch_size=BATCH_SIZE,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        logging_steps=50,
        learning_rate=LEARNING_RATE,
        save_total_limit=2,
        report_to="none",  # Disable wandb
    )
    
    # Trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=valid_dataset,
        data_collator=data_collator,
        compute_metrics=compute_metrics,
    )
    
    # Train
    print("\n5. Starting training...")
    trainer.train()
    
    # Save
    print(f"\n6. Saving model to {OUTPUT_DIR}...")
    model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    
    # Save label mappings
    import json
    with open(f"{OUTPUT_DIR}/label_mapping.json", "w") as f:
        json.dump({"id2label": id2label, "label2id": label2id}, f)
    
    print("\n" + "=" * 50)
    print("Training complete!")
    print(f"Model saved to: {OUTPUT_DIR}")
    print("=" * 50)


if __name__ == "__main__":
    main()
