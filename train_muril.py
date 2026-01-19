import pandas as pd
from datasets import Dataset, ClassLabel
from transformers import AutoTokenizer, AutoModelForSequenceClassification, Trainer, TrainingArguments
from sklearn.model_selection import train_test_split
import torch
import os

# 1. Load Data
# We read the CSV directly to handle splitting and label mapping manually for clarity
print("Loading dataset...")
df = pd.read_csv("train.csv")

# 2. Prepare Labels
# Get unique labels and create a mapping
labels_list = sorted(list(set(df["label"])))
label2id = {label: i for i, label in enumerate(labels_list)}
id2label = {i: label for i, label in enumerate(labels_list)}
num_labels = len(labels_list)

print(f"Found {num_labels} labels: {labels_list}")

df["label_id"] = df["label"].map(label2id)

# 3. Train/Test Split
train_df, valid_df = train_test_split(df, test_size=0.2, random_state=42, stratify=df["label"])

train_dataset = Dataset.from_pandas(train_df)
valid_dataset = Dataset.from_pandas(valid_df)

# 4. Tokenizer & Model
# Switched to google/muril-base-cased because:
# 1. It is not gated (no login required).
# 2. It is specifically optimized for transliterated (Hinglish) text.
model_ckpt = "google/muril-base-cased"
tokenizer = AutoTokenizer.from_pretrained(model_ckpt)

def tokenize(batch):
    return tokenizer(batch["text"], padding="max_length", truncation=True, max_length=64)

print("Tokenizing...")
train_dataset = train_dataset.map(tokenize, batched=True)
valid_dataset = valid_dataset.map(tokenize, batched=True)

# Remove non-tensor columns
train_dataset = train_dataset.remove_columns(["text", "label", "__index_level_0__"])
valid_dataset = valid_dataset.remove_columns(["text", "label", "__index_level_0__"])

# Rename label_id to labels (expected by HuggingFace)
train_dataset = train_dataset.rename_column("label_id", "labels")
valid_dataset = valid_dataset.rename_column("label_id", "labels")

train_dataset.set_format("torch")
valid_dataset.set_format("torch")

print("Initializing model...")
model = AutoModelForSequenceClassification.from_pretrained(
    model_ckpt, 
    num_labels=num_labels,
    id2label=id2label,
    label2id=label2id
)

# 5. Training
training_args = TrainingArguments(
    output_dir="./indicbert_results",
    num_train_epochs=3,
    per_device_train_batch_size=8,  # Smaller batch size for safety
    per_device_eval_batch_size=8,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    logging_steps=10,
    learning_rate=2e-5,
    save_total_limit=2
)

def compute_metrics(eval_pred):
    from sklearn.metrics import accuracy_score
    logits, labels = eval_pred
    predictions = torch.argmax(torch.from_numpy(logits), dim=-1)
    return {"accuracy": accuracy_score(labels, predictions)}

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=valid_dataset,
    compute_metrics=compute_metrics
)

print("Starting training...")
trainer.train()

# 6. Save Final Model
print("Saving model...")
model.save_pretrained("./indicbert_model")
tokenizer.save_pretrained("./indicbert_model")
print("Done!")

