import fasttext
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
import torch
import pandas as pd
import sys

# Test Inputs
# A mix of English, Hinglish, and Hindi queries
test_queries = [
    "I want to book an appointment with Dr Rajesh",
    "Mujhe Dr Abjad ka number lagana hai",
    "डॉक्टर राजेश से अपॉइंटमेंट चाहिए",
    "Find a cardiologist near me",
    "Book an appointment for tomorrow",
    "Kal ka slot chahiye",
    "Hospital search karna hai",
    "Mera mobile number 9988776655 hai",
    "Cancel my booking",
    "Mujhe samajh nahi aaya",
    "Appointment confirm kar do",
    "I live in Mumbai",
    "Male"
]

results = []

print("Loading FastText model...")
try:
    ft_model = fasttext.load_model("intent_model.bin")
    ft_available = True
except Exception as e:
    print(f"Could not load FastText model: {e}")
    ft_available = False

print("Loading IndicBERT model...")
try:
    ind_tokenizer = AutoTokenizer.from_pretrained("./indicbert_model")
    ind_model = AutoModelForSequenceClassification.from_pretrained("./indicbert_model")
    # Load label mapping
    id2label = ind_model.config.id2label
    
    classifier = pipeline("text-classification", model=ind_model, tokenizer=ind_tokenizer)
    ind_available = True
except Exception as e:
    print(f"Could not load IndicBERT model: {e}")
    ind_available = False

print(f"\nEvaluating on {len(test_queries)} queries...\n")

for query in test_queries:
    row = {"Query": query}
    
    # FastText Prediction
    if ft_available:
        labels, probs = ft_model.predict(query)
        # Clean label (remove __label__)
        label = labels[0].replace("__label__", "")
        # score = probs[0]
        row["FastText"] = label
    else:
        row["FastText"] = "N/A"
        
    # MuRIL/IndicBERT Prediction
    if ind_available:
        try:
            pred = classifier(query)[0]
            row["Transformer"] = pred['label']
            # pred['score']
        except Exception as e:
            row["Transformer"] = "Error"
    else:
        row["Transformer"] = "N/A"
        
    results.append(row)

# Print Table
df = pd.DataFrame(results)
print(df.to_markdown(index=False))

# If available, we could check accuracy if we had ground truth for these.
# For now, just qualitative comparison.
