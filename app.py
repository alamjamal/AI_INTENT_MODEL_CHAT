from flask import Flask, request, jsonify
from flask_cors import CORS
import fasttext
from rapidfuzz import process, fuzz
# Import lists from generate_data.py to avoid duplication
from generate_data import doctors, hospitals, cities

app = Flask(__name__)
CORS(app) # Enable CORS for all routes

# Load Models
# 1. Intent Model (FastText)
#hello
try:
    intent_model = fasttext.load_model("intent_model.bin")
    test='alam'
    intent={}
    print("✅ Intent model loaded.")
except Exception as e:
    print(f"❌ Failed to load intent model: {e}")
    intent_model = None

# 2. Language ID Model (FastText)
try:
    lang_model = fasttext.load_model("lid.176.ftz")
    print("✅ Language ID model loaded.")
except Exception as e:
    print(f"❌ Failed to load language model: {e}")
    lang_model = None

def detect_language(text):
    if not lang_model:
        return "en"  # Default to English
    try:
        # Get top 3 predictions
        predictions = lang_model.predict(text, k=3)
        labels = [l.replace("__label__", "") for l in predictions[0]]
        
        # Primary detection
        top_lang = labels[0]
        
        # Only support Hindi, English, and Hinglish for this domain
        # If model detects Hindi -> return 'hi'
        # If model detects English -> return 'en'
        # If model detects other (Italian, Spanish, etc.) on short text, it's likely Hinglish
        if top_lang == 'hi':
            return 'hi'
        elif top_lang == 'en':
            return 'en'
        else:
            # Heuristic: Short text in other languages is often Hinglish misclassified
            # Check if Hindi or English is in alternatives
            for l in labels:
                if l == 'hi':
                    return 'hi'
                if l == 'en':
                    return 'en'
            # Default to Hinglish/English for this medical domain
            return 'hinglish'
    except:
        return "en"

import re

def extract_entities(text, intent):
    entities = {}
    
    # Helper: Token-level fuzzy matching
    # Instead of matching entire text, we check each word and bigram
    def find_best_entity_match(text, known_list, threshold=80):
        words = text.lower().split()
        best_match = None
        best_score = 0
        
        # Check single words
        for word in words:
            if len(word) < 3:  # Skip very short words like "dr", "ko", "hai"
                continue
            match = process.extractOne(word, known_list, scorer=fuzz.ratio)
            if match and match[1] > best_score and match[1] >= threshold:
                best_match = match[0]
                best_score = match[1]
        
        # Check bigrams (two consecutive words like "abjad karimi")
        for i in range(len(words) - 1):
            bigram = f"{words[i]} {words[i+1]}"
            match = process.extractOne(bigram, known_list, scorer=fuzz.WRatio)
            if match and match[1] > best_score and match[1] >= threshold:
                best_match = match[0]
                best_score = match[1]
        
        return (best_match, best_score) if best_match else None

    # Logic: If intent relates to doctors, look for doctor names
    if "doctor" in intent or "appointment" in intent or "choose_doctor" in intent:
        match = find_best_entity_match(text, doctors, threshold=75)
        if match:
            entities["doctor"] = {"name": match[0], "score": match[1]}

    # Logic: If intent relates to hospitals, look for hospital names
    if "hospital" in intent or "choose_hospital" in intent:
        match = find_best_entity_match(text, hospitals, threshold=75)
        if match:
            entities["hospital"] = {"name": match[0], "score": match[1]}

    # Logic: Look for cities (general entity)
    match = process.extractOne(text, cities, scorer=fuzz.ratio)
    if match and match[1] > 85: 
         entities["city"] = {"name": match[0], "score": match[1]}

    # Logic: Extract Mobile (10 digits)
    if "mobile" in intent or "details" in intent:
        mobile_match = re.search(r'\b\d{10}\b', text)
        if mobile_match:
            entities["mobile"] = {"value": mobile_match.group(0)}

    # Logic: Extract Age (1-3 digits)
    if "age" in intent:
        age_match = re.search(r'\b\d{1,3}\b', text)
        if age_match:
            entities["age"] = {"value": int(age_match.group(0))}

    return entities

@app.route('/parse', methods=['POST'])
def parse_intent():
    if not intent_model:
        return jsonify({"error": "Model not loaded"}), 500
        
    data = request.json
    text = data.get("text", "")
    
    if not text:
        return jsonify({"error": "No text provided"}), 400

    # 1. Detect Intent
    labels, probs = intent_model.predict(text)
    intent = labels[0].replace("__label__", "")
    confidence = float(probs[0])
    
    # 2. Detect Language
    language = detect_language(text)
    
    # 3. Extract Entities (Fuzzy)
    entities = extract_entities(text, intent)
    
    response = {
        "text": text,
        "intent": intent,
        "confidence": confidence,
        "language": language,
        "entities": entities
    }
    
    return jsonify(response)

if __name__ == '__main__':
    print("🚀 Starting AI Chat API...")
    app.run(port=5001, debug=True)
