"""
Generate BIO-tagged NER training data for doctor/hospital/city names.
BIO Format:
  - B-DOCTOR: Beginning of doctor name
  - I-DOCTOR: Inside doctor name (multi-word)
  - B-HOSPITAL: Beginning of hospital name
  - I-HOSPITAL: Inside hospital name
  - B-CITY: Beginning of city name
  - O: Outside (not an entity)

Output: ner_train.txt (CoNLL format)
"""

import random
import json

# Entity vocabularies
doctors = [
    "Rajesh", "Anita", "Suresh", "Priya", "Vikram", "Neha", "Ravi", "Sonia", "Mehta", "Khan", 
    "Singh", "Sharma", "Verma", "Gupta", "Patel", "Amit", "Sneha", "Arjun", "Rakesh", "Deepa", 
    "Anjali", "Karan", "Simran", "Pooja", "Rahul", "Nisha", "Aditya", "Kavita", "Sanjay", "Meera",
    "Abjad", "Alam", "Ahmed", "Ali", "Hassan", "Hussain", "Imran", "Junaid", "Kamran", "Faisal",
    "Abjad Karimi", "Rajesh Kumar", "Priya Sharma", "Vikram Singh", "Neha Gupta"  # Multi-word
]

hospitals = [
    "Apollo", "Fortis", "Max", "AIIMS", "Medanta", "Manipal", "Care", "Narayana",
    "Columbia Asia", "KIMS", "Lilavati", "Sir Ganga Ram", "Jupiter", "Sterling", "Global",
    "City Hospital", "General Hospital", "Test Hospital", "Rainbow Hospital"  # Multi-word
]

cities = [
    "Delhi", "Mumbai", "Pune", "Bangalore", "Chennai", "Kolkata", "Hyderabad", "Jaipur",
    "Lucknow", "Patna", "Indore", "Bhopal", "Nagpur", "Kochi", "Ahmedabad", "Surat"
]

# Sentence templates with placeholders
templates = {
    "en": [
        "I want to book Dr {doctor}",
        "Find Dr {doctor} for me",
        "Is Dr {doctor} available today",
        "Book appointment with Dr {doctor}",
        "Schedule at {hospital}",
        "Find {hospital} in {city}",
        "I need a doctor at {hospital}",
        "Dr {doctor} at {hospital}",
        "Show doctors in {city}",
        "Any hospital in {city}",
        "{doctor} ka appointment",
        "Dr {doctor} please"
    ],
    "hi_en": [
        "muje Dr {doctor} chahiye",
        "Dr {doctor} ka appointment book karo",
        "{doctor} se milna hai",
        "muje {doctor} ko dikhana hai",
        "{hospital} me appointment lo",
        "{hospital} hospital me book karo",
        "{city} me hospital dhundo",
        "Dr {doctor} {city} me hai kya",
        "{doctor} ka schedule batao",
        "{hospital} ke doctors dikhao",
        "muje {doctor} ka chahiye",
        "{doctor} wala appointment"
    ],
    "hi": [
        "डॉ {doctor} चाहिए",
        "डॉ {doctor} का अपॉइंटमेंट",
        "{doctor} से मिलना है",
        "{hospital} में बुक करो",
        "{city} का अस्पताल",
        "डॉ {doctor} {hospital} में",
        "{hospital} के डॉक्टर दिखाओ"
    ]
}

def tokenize_with_bio(sentence, entities_used):
    """
    Tokenize sentence and assign BIO tags based on entities used.
    Returns list of (token, tag) tuples.
    """
    # Simple whitespace tokenization
    tokens = sentence.split()
    tags = ["O"] * len(tokens)
    
    # Mark entities
    sentence_lower = sentence.lower()
    
    for entity_type, entity_value in entities_used:
        entity_tokens = entity_value.split()
        entity_len = len(entity_tokens)
        
        # Find entity in tokens (case-insensitive)
        for i in range(len(tokens) - entity_len + 1):
            match = True
            for j in range(entity_len):
                # Check if token matches (handle Dr prefix)
                token_clean = tokens[i+j].lower().replace(".", "")
                entity_clean = entity_tokens[j].lower()
                if token_clean != entity_clean and not (token_clean == "dr" and j == 0):
                    match = False
                    break
            
            if match:
                # Skip "Dr" prefix for tagging
                start_idx = i
                if tokens[i].lower().replace(".", "") == "dr":
                    tags[i] = "O"  # Dr is not part of entity
                    start_idx = i + 1
                
                for j in range(start_idx, i + entity_len):
                    if j < len(tokens):
                        if j == start_idx:
                            tags[j] = f"B-{entity_type}"
                        else:
                            tags[j] = f"I-{entity_type}"
    
    return list(zip(tokens, tags))

def generate_sentence(template):
    """Generate a sentence with random entities and return (sentence, entities_used)."""
    entities_used = []
    sentence = template
    
    # Replace placeholders
    if "{doctor}" in sentence:
        doc = random.choice(doctors)
        sentence = sentence.replace("{doctor}", doc)
        entities_used.append(("DOCTOR", doc))
    
    if "{hospital}" in sentence:
        hosp = random.choice(hospitals)
        sentence = sentence.replace("{hospital}", hosp)
        entities_used.append(("HOSPITAL", hosp))
    
    if "{city}" in sentence:
        city = random.choice(cities)
        sentence = sentence.replace("{city}", city)
        entities_used.append(("CITY", city))
    
    return sentence, entities_used

def main():
    all_data = []
    
    # Generate sentences for each language variant
    for lang, lang_templates in templates.items():
        for template in lang_templates:
            # Generate multiple variations with different entities
            for _ in range(20):  # 20 variations per template
                sentence, entities_used = generate_sentence(template)
                tagged = tokenize_with_bio(sentence, entities_used)
                all_data.append(tagged)
    
    # Shuffle
    random.shuffle(all_data)
    
    # Write CoNLL format
    with open("ner_train.txt", "w", encoding="utf-8") as f:
        for sentence_tags in all_data:
            for token, tag in sentence_tags:
                f.write(f"{token}\t{tag}\n")
            f.write("\n")  # Empty line between sentences
    
    # Also write JSON format for easier processing
    with open("ner_train.json", "w", encoding="utf-8") as f:
        json_data = []
        for sentence_tags in all_data:
            tokens = [t[0] for t in sentence_tags]
            tags = [t[1] for t in sentence_tags]
            json_data.append({"tokens": tokens, "ner_tags": tags})
        json.dump(json_data, f, ensure_ascii=False, indent=2)
    
    print(f"Generated {len(all_data)} NER training sentences")
    print(f"Output: ner_train.txt (CoNLL format)")
    print(f"Output: ner_train.json (JSON format)")
    
    # Sample output
    print("\n--- Sample Data ---")
    for i in range(3):
        print(all_data[i])

if __name__ == "__main__":
    main()
