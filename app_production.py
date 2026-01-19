"""
Production-Ready AI Chat API
Uses HuggingFace Transformers for:
  1. Intent Classification (MuRIL fine-tuned)
  2. NER - Custom trained + Babelscape fallback
  3. Regex fallback for entity extraction

NO STATIC DATA - Uses trained NER models for entity extraction.

Usage:
  source venv/bin/activate
  python app_production.py

Endpoints:
  POST /parse - Parse user input and extract intent + entities
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import re
import os

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*", "methods": ["GET", "POST", "OPTIONS"]}})

# ============================================================
# GLOBAL MODEL VARIABLES
# ============================================================
intent_pipeline = None
custom_ner_pipeline = None
babelscape_ner_pipeline = None
id2label = None

# ============================================================
# 1. INTENT MODEL (MuRIL / IndicBERT)
# ============================================================
def load_intent_model():
    """Load HuggingFace intent classification model."""
    global intent_pipeline, id2label
    if intent_pipeline is not None:
        return intent_pipeline
    
    try:
        from transformers import pipeline
        
        if os.path.exists("./indicbert_model"):
            print("Loading Intent Model (fine-tuned IndicBERT)...")
            intent_pipeline = pipeline(
                "text-classification",
                model="./indicbert_model",
                tokenizer="./indicbert_model"
            )
            import json
            with open("./indicbert_model/config.json") as f:
                config = json.load(f)
                id2label = config.get("id2label", {})
            print("✅ Fine-tuned intent model loaded")
        else:
            print("⚠️  No fine-tuned intent model found. Using rule-based fallback.")
            intent_pipeline = None
            
        return intent_pipeline
    except Exception as e:
        print(f"❌ Intent model failed: {e}")
        return None


def classify_intent_rules(text):
    """Rule-based intent classification fallback."""
    text_lower = text.lower()
    
    cancel_words = ['cancel', 'cancle', 'close', 'band', 'ruko', 'nahi chahiye', 'nahi chaiye', 'rehne do']
    if any(word in text_lower for word in cancel_words):
        return "cancel", 0.9
    
    greet_words = ['hi', 'hello', 'namaste', 'hey', 'start', 'good morning']
    if any(word in text_lower for word in greet_words):
        return "greeting", 0.9
    
    schedule_words = ['schedule', 'timing', 'time', 'available', 'kab']
    if any(word in text_lower for word in schedule_words):
        return "ask_schedule", 0.85
    
    hospital_words = ['hospital', 'clinic', 'nursing home', 'medical center']
    if any(word in text_lower for word in hospital_words):
        return "choose_hospital", 0.85
    
    doctor_words = ['doctor', 'dr', 'appointment', 'book', 'chahiye', 'milna', 'dikhao']
    if any(word in text_lower for word in doctor_words):
        return "choose_doctor", 0.8
    
    confirm_words = ['yes', 'haan', 'ha', 'confirm', 'ok', 'okay', 'thik']
    if any(word in text_lower for word in confirm_words):
        return "confirm_booking", 0.85
    
    return "choose_doctor", 0.6


# ============================================================
# 2. NER MODELS (Custom Trained + Babelscape Fallback)
# ============================================================

def load_custom_ner_model():
    """Load custom trained NER model for doctor/hospital/city."""
    global custom_ner_pipeline
    if custom_ner_pipeline is not None:
        return custom_ner_pipeline
    
    if os.path.exists("./ner_model"):
        print("Loading Custom NER Model...")
        try:
            from transformers import pipeline
            custom_ner_pipeline = pipeline(
                "ner",
                model="./ner_model",
                tokenizer="./ner_model",
                aggregation_strategy="simple"
            )
            print("✅ Custom NER model loaded")
            return custom_ner_pipeline
        except Exception as e:
            print(f"⚠️ Custom NER model failed: {e}")
            return None
    else:
        print("⚠️ No custom NER model found at ./ner_model")
        return None


def load_babelscape_ner_model():
    """Load Babelscape multilingual NER as fallback."""
    global babelscape_ner_pipeline
    if babelscape_ner_pipeline is not None:
        return babelscape_ner_pipeline
    
    print("Loading Babelscape NER Model (fallback)...")
    try:
        from transformers import pipeline
        babelscape_ner_pipeline = pipeline(
            "ner",
            model="Babelscape/wikineural-multilingual-ner",
            aggregation_strategy="simple"
        )
        print("✅ Babelscape NER model loaded")
        return babelscape_ner_pipeline
    except Exception as e:
        print(f"⚠️ Babelscape NER model failed: {e}")
        return None


# ============================================================
# 3. ENTITY EXTRACTION (NER-based, no static data)
# ============================================================

def extract_entities_custom_ner(text):
    """Extract entities using custom trained NER model."""
    entities = {}
    
    ner = load_custom_ner_model()
    if ner is None:
        return entities
    
    try:
        results = ner(text)
        
        for ent in results:
            word = ent["word"].replace("##", "").strip()
            label = ent["entity_group"]
            score = ent["score"]
            
            # Map our custom NER labels
            if label == "DOCTOR" and score > 0.3:
                if "doctor" not in entities or entities["doctor"]["score"] < score:
                    entities["doctor"] = {"name": word, "score": round(score, 3), "source": "custom_ner"}
            elif label == "HOSPITAL" and score > 0.3:
                if "hospital" not in entities or entities["hospital"]["score"] < score:
                    entities["hospital"] = {"name": word, "score": round(score, 3), "source": "custom_ner"}
            elif label == "CITY" and score > 0.3:
                if "city" not in entities or entities["city"]["score"] < score:
                    entities["city"] = {"name": word, "score": round(score, 3), "source": "custom_ner"}
    except Exception as e:
        print(f"Custom NER error: {e}")
    
    return entities


def extract_entities_babelscape_ner(text):
    """Extract entities using Babelscape NER (fallback)."""
    entities = {}
    
    ner = load_babelscape_ner_model()
    if ner is None:
        return entities
    
    try:
        results = ner(text)
        
        for ent in results:
            word = ent["word"].replace("##", "").strip()
            label = ent["entity_group"]
            score = ent["score"]
            
            # Map Babelscape labels to our entity types
            if label == "PER" and score > 0.5:
                if "doctor" not in entities:
                    entities["doctor"] = {"name": word, "score": round(score, 3), "source": "babelscape_ner"}
            elif label == "ORG" and score > 0.5:
                if "hospital" not in entities:
                    entities["hospital"] = {"name": word, "score": round(score, 3), "source": "babelscape_ner"}
            elif label == "LOC" and score > 0.5:
                if "city" not in entities:
                    entities["city"] = {"name": word, "score": round(score, 3), "source": "babelscape_ner"}
    except Exception as e:
        print(f"Babelscape NER error: {e}")
    
    return entities


def extract_entities_regex(text):
    """Regex-based entity extraction for mobile/age only."""
    entities = {}
    
    # Mobile number
    mobile_match = re.search(r'\b\d{10}\b', text)
    if mobile_match:
        entities["mobile"] = {"value": mobile_match.group(0), "source": "regex"}
    
    # Age
    age_match = re.search(r'\b(\d{1,3})\s*(?:years?|yrs?|saal|साल)?\b', text)
    if age_match:
        age_val = int(age_match.group(1))
        if 1 <= age_val <= 120:
            entities["age"] = {"value": age_val, "source": "regex"}
    
    # "Dr {name}" pattern - simple extraction
    dr_match = re.search(r'(?:dr\.?|doctor)\s+(\w+)', text, re.IGNORECASE)
    if dr_match and "doctor" not in entities:
        entities["doctor"] = {"name": dr_match.group(1).title(), "source": "regex"}
    
    # "{name} ka/ko/chahiye" pattern for Hindi
    hinglish_match = re.search(r'(\w+)\s+(?:ka|ko|chahiye|dikhao|batao)', text, re.IGNORECASE)
    if hinglish_match and "doctor" not in entities:
        name = hinglish_match.group(1)
        skip_words = {'muje', 'mujhe', 'appointment', 'schedule', 'doctor', 'hospital', 'aaj', 'kal', 'timing', 'time'}
        if name.lower() not in skip_words and len(name) > 2:
            entities["doctor"] = {"name": name.title(), "source": "regex"}
    
    return entities


def combine_entities(text, intent):
    """Combine entities from Custom NER, Babelscape NER, and Regex."""
    entities = {}
    
    # 1. Try custom trained NER first
    custom_entities = extract_entities_custom_ner(text)
    entities.update(custom_entities)
    
    # 2. Fallback to Babelscape NER for missing entities
    if not entities.get("doctor") or not entities.get("hospital"):
        babelscape_entities = extract_entities_babelscape_ner(text)
        for k, v in babelscape_entities.items():
            if k not in entities:
                entities[k] = v
    
    # 3. Regex patterns for mobile, age, and simple patterns
    regex_entities = extract_entities_regex(text)
    for k, v in regex_entities.items():
        if k not in entities:
            entities[k] = v
    
    return entities


# ============================================================
# 4. LANGUAGE DETECTION
# ============================================================

def detect_language(text):
    """Simple language detection."""
    if re.search(r'[\u0900-\u097F]', text):
        return 'hi'
    
    hinglish_words = ['muje', 'mujhe', 'chahiye', 'karo', 'dikhao', 'batao', 'haan', 'nahi', 'hai', 'ka']
    if any(word in text.lower() for word in hinglish_words):
        return 'hinglish'
    
    return 'en'


# ============================================================
# 5. API ENDPOINTS
# ============================================================

@app.route('/parse', methods=['POST'])
def parse_intent():
    """Main endpoint for parsing user input."""
    data = request.json
    text = data.get("text", "").strip()
    
    if not text:
        return jsonify({"error": "No text provided"}), 400
    
    text_lower = text.lower()
    
    # 1. Intent Classification
    intent_model = load_intent_model()
    if intent_model:
        result = intent_model(text)[0]
        intent = result["label"]
        confidence = round(result["score"], 3)
    else:
        intent, confidence = classify_intent_rules(text)
    
    # 2. POST-PROCESSING: Override intent for specific patterns
    schedule_keywords = ['schedule', 'timing', 'samay', 'kab', 'available', 'opd', 'time kya', 'check kro', 'batao']
    if any(kw in text_lower for kw in schedule_keywords) and 'book' not in text_lower and 'appointment' not in text_lower:
        intent = "ask_schedule"
        confidence = 0.90
    
    cancel_keywords = ['cancel', 'cancle', 'close', 'band', 'ruko', 'nahi chahiye', 'nahi chaiye', 'rehne do']
    if any(kw in text_lower for kw in cancel_keywords):
        intent = "cancel"
        confidence = 0.95
    
    # 3. Language Detection
    language = detect_language(text)
    
    # 4. Entity Extraction (NER-based, no static data)
    entities = combine_entities(text, intent)
    
    return jsonify({
        "text": text,
        "intent": intent,
        "confidence": confidence,
        "language": language,
        "entities": entities
    })


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "intent_model": intent_pipeline is not None or os.path.exists("./indicbert_model"),
        "custom_ner_model": custom_ner_pipeline is not None or os.path.exists("./ner_model"),
        "babelscape_ner_model": babelscape_ner_pipeline is not None
    })


if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("🚀 ByApp AI Chat API - Production Server")
    print("=" * 50)
    
    # Pre-load models
    load_intent_model()
    load_custom_ner_model()
    
    print("=" * 50 + "\n")
    app.run(port=5001, debug=True)
