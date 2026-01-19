import csv
import random

# Existing data from train.txt will be read, but we will also generate fresh data.
# We will overwrite train.txt with the combined set (deduplicated) and write train.csv.

# EXPANDED VOCABULARY FOR 10X DATA GENERATION
doctors = [
    "Rajesh", "Anita", "Suresh", "Priya", "Vikram", "Neha", "Ravi", "Sonia", "Mehta", "Khan", "Singh", "Sharma", "Verma", "Gupta", "Patel",
    "Amit", "Sneha", "Arjun", "Rakesh", "Deepa", "Anjali", "Karan", "Simran", "Pooja", "Rahul", "Nisha", "Aditya", "Kavita", "Sanjay", "Meera",
    "Dr. Hathi", "Dr. J.P.", "Dr. Strange", "Dr. House", "Dr. Who", "Vivek", "Preeti", "Alok", "Nandini", "Rohan", "Ishaan", "Farhan", "Zoya",
    "Kabir", "Aisha", "Manoj", "Kiran", "Vijay", "Lata", "Gaurav", "Swati", "Nitin", "Pallavi", "Ashok", "Ritu", "Chetan", "Bhavna", "Harsh",
    "Abjad", "Alam", "Ahmed", "Ali", "Hassan", "Hussain", "Imran", "Junaid", "Kamran", "Faisal", "Bilal", "Tariq", "Zaid", "Omar", "Usman"
]

hospitals = [
    "Apollo", "Fortis", "Max", "AIIMS", "Medanta", "Manipal", "City Hospital", "General Hospital", "Care", "Narayana",
    "Columbia Asia", "KIMS", "Breach Candy", "Lilavati", "Tata Memorial", "Sir Ganga Ram", "Jupiter", "Sterling", "Global", "Moolchand",
    "Saifee", "Jaslok", "Hinduja", "Kokilaben", "Reliance", "Wockhardt", "Aster", "Sims", "Sunshine", "Rainbow"
]

cities = [
    "Delhi", "Mumbai", "Pune", "Bangalore", "Chennai", "Kolkata", "Hyderabad", "Jaipur", "Lucknow", "Patna",
    "Indore", "Bhopal", "Nagpur", "Kochi", "Thiruvananthapuram", "Ahmedabad", "Surat", "Vadodara", "Rajkot", "Kanpur",
    "Varanasi", "Agra", "Meerut", "Ghaziabad", "Faridabad", "Ludhiana", "Amritsar", "Chandigarh", "Coimbatore", "Madurai"
]

districts = [
    "South Delhi", "Andheri", "Whitefield", "Noida", "Gurgaon", "Bandra", "Jayanagar", "Anna Nagar", "Salt Lake", "Banjara Hills",
    "Koramangala", "HSR Layout", "Gomti Nagar", "Vashi", "Thane", "Dwarka", "Rohini", "Connaught Place", "Powai", "Colaba"
]

relations = ["father", "mother", "sister", "brother", "wife", "husband", "son", "daughter", "friend", "cousin", "grandfather", "grandmother", "uncle", "aunt"]

intents = {
    "__label__greeting": {
        "en": [
            "Hi", "Hello", "Hey", "Good morning", "Good afternoon", "Good evening", "Hi bot", "Hello chatbot", 
            "Start", "Begin", "I want to start", "Menu", "Help", "Are you there?", "Wake up", "Is anyone there?", "Hola", "Greetings",
            "Yo", "Hi there", "Hello friend", "Good day", "Start chat", "Initiate", "Launch", "Open menu"
        ],
        "hi_en": [
            "Namaste", "Pranam", "Salam", "Hi kaise ho", "Hello ji", "Bot start karo", "Shuru karein", 
            "Hello appointment chahiye", "Baat karni hai", "Kaise hain aap", "Kya haal hai", "Sab badhiya?", 
            "Hello bhai", "Sunno", "Oye bot", "Hello sir", "Madam namaste"
        ],
        "hi": [
            "नमस्ते", "प्रणाम", "हेलो", "सुप्रभात", "शुरू करें", "नमस्कार", "बॉट नमस्ते", "बातचीत शुरू करें", "हाय", "कैसे हो",
            "नमस्ते जी", "शुभ प्रभात", "शुभ संध्या", "आंबेडकर नगर", "राम राम", "जय श्री राम", "सलाम वालेकुम", "सत श्री अकाल"
        ]
    },
    "__label__choose_doctor": {
        "en": [
            "I want to book a doctor", "Search doctor", "Find a doctor", "Need a doctor", "Doctor appointment", 
            "Book appointment with doctor", "Connect me to a doctor", "I need medical consultation", 
            "Select doctor", "Choose doctor", "Look for a doctor", "Show me doctors", "List of doctors", "Who is available?",
            "Any doctors nearby?", "I need to see a physician", "Medical help needed", "Consult a specialist",
            "I want to book an appointment", "Get me an appointment", "Book appointment", "Need appointment"
        ],
        "hi_en": [
            "Mujhe doctor chahiye", "Doctor dhundo", "Doctor search karo", "Doctor se milna hai", 
            "Appointment book karni hai doctor ke sath", "Koi acha doctor batao", "Doctor wala option",
            "Doctor select karna hai", "Doctor dikhao", "Doctor ki list do", "Kaunsa doctor free hai?", 
            "Doctor milenga kya?", "Consultation chahiye", "Ilaj karwana hai",
            "Muje appointment lena hai", "Appointment chahiye", "Appointment lena hai", "Muje book karna hai"
        ],
        "hi": [
            "मुझे डॉक्टर चाहिए", "डॉक्टर खोजें", "डॉक्टर से अपॉइंटमेंट", "डॉक्टर बुक करना है", "डॉक्टर दिखाओ", 
            "चिकित्सक की जरूरत है", "डॉक्टर वाला विकल्प", "इलाज करवाना है", "डॉक्टर से मिलना है", "अच्छे डॉक्टर बताओ",
            "डॉक्टर की सूची", "कौन उपलब्ध है?", "चिकित्सकीय परामर्श", "डॉक्टर अपोइंटमेंट",
            "मुझे अपॉइंटमेंट लेना है", "अपॉइंटमेंट चाहिए", "बुकिंग करनी है"
        ]
    },
    "__label__choose_hospital": {
        "en": [
            "Search hospital", "Find a hospital", "I need a hospital", "Hospital appointment", "Look for hospitals",
            "Show me hospitals", "Book in hospital", "Go to hospital", "Select hospital", "List of clinics", 
            "Medical center", "Nursing home", "Where is the hospital?", "Nearest hospital", "Hospital booking"
        ],
        "hi_en": [
            "Mujhe hospital chahiye", "Hospital dhundo", "Hospital search karo", "Hospital jana hai",
            "Hospital wala option", "Hospital dikhao", "Hospital select karna hai", "Koi clinic batao", 
            "Nursing home jana hai", "Hospital kahan hai", "Pass wala hospital", "Hospital ki list"
        ],
        "hi": [
            "मुझे अस्पताल चाहिए", "हॉस्पिटल खोजें", "अस्पताल बुक करना है", "हॉस्पिटल दिखाओ", "अस्पताल वाला विकल्प",
            "हॉस्पिटल जाना है", "अस्पताल कहां है", "नजदीकी अस्पताल", "क्लीनिक दिखाओ", "इलाज केंद्र", "अस्पताल की बुकिंग"
        ]
    },
    "__label__provide_doctor_name": {
        "en": [
            "Dr {name}", "Doctor {name}", "I want Dr {name}", "Search for Dr {name}", "Is Dr {name} available?",
            "Name is {name}", "{name}", "Dr. {name}", "Appointment with {name}", "Book {name}", "Consult {name}",
            "Where is Dr {name}?", "Dr {name} please", "Looking for {name}"
        ],
        "hi_en": [
            "Dr {name} chahiye", "Doctor {name} ko dhundo", "Mera doctor {name} hai", "Naam {name} hai", 
            "Kya {name} available hai?", "Dr {name} se milna hai", "{name} ka number lagao", "Doctor {name} hain kya?",
            "{name} ko dikhana hai", "Sirf {name} chahiye", "{name} wala appointment"
        ],
        "hi": [
            "डॉक्टर {name}", "डॉ {name} चाहिए", "मेरा डॉक्टर {name} है", "नाम {name} है", "{name} से मिलना है",
            "क्या डॉ {name} उपलब्ध हैं?", "{name} का अपॉइंटमेंट", "डॉ {name} को दिखाओ", "केवल {name}", "{name} जी"
        ]
    },
    "__label__provide_hospital_name": {
        "en": [
            "{hosp}", "{hosp} hospital", "I want {hosp}", "Search {hosp}", "Hospital {hosp}", "In {city}", 
            "Hospital in {city}", "{district}", "Near {district}", "Book at {hosp}", "Go to {hosp}", 
            "Is there a {hosp}?", "Center in {city}", "Clinic at {district}"
        ],
        "hi_en": [
            "Tumhara hospital {hosp} hai", "{hosp} dhundo", "Mera hospital {hosp} hai", "{city} me hospital",
            "{district} ke pass", "{hosp} me book karo", "{hosp} jana hai", "{city} wala hospital", "{hosp} kahan hai"
        ],
        "hi": [
            "{hosp} अस्पताल", "{hosp} चाहिए", "{city} में अस्पताल", "{hosp} में", "{district} के पास",
            "{hosp} बुक करो", "{hosp} जाना है", "{city} वाला", "{district} में"
        ]
    },
    "__label__select_from_list": {
        "en": [
            "Option {n}", "Number {n}", "Select {n}", "{n}", "The {nth} one", "Choose {n}", "First one", "Second one", 
            "Last one", "This one", "That one", "Of course {n}", "I pick {n}", "Make it {n}"
        ],
        "hi_en": [
            "Option {n} chunlo", "Number {n} select karo", "{n} wala", "{nth} wala", "Pahla wala", "Dusra wala", 
            "{n} number", "Ye wala", "Wo wala", "{n} thik hai", "{n} final karo"
        ],
        "hi": [
            "विकल्प {n}", "नंबर {n}", "{n} चुनें", "{n} वाला", "पहला", "दूसरा", "तीसरा", "चौथा", "{n} नंबर",
            "यह वाला", "वह वाला", "{n} सही है", "{n} पक्का करो"
        ]
    },
    "__label__select_date": {
        "en": [
            "Today", "Tomorrow", "Select today", "Select tomorrow", "Book for today", "Book for tomorrow",
            "Date today", "Date tomorrow", "This afternoon", "This evening", "Next slot", "Earliest slot"
        ],
        "hi_en": [
            "Aaj", "Kal", "Aaj ka", "Kal ka", "Aaj ke liye", "Kal ke liye", "Aaj book karo", "Kal book karo",
            "Aaj wala", "Abhi chahiye", "Jaldi se jaldi", "Shaam ko", "Subah"
        ],
        "hi": [
            "आज", "कल", "आज का", "कल का", "आज के लिए", "कल के लिए", "आज वाला", "परसों", "अभी", "जल्दी",
            "शाम का", "सुबह का"
        ]
    },
    "__label__confirm_booking": {
        "en": [
            "Yes", "Confirm", "Yes confirm", "Book it", "Proceed", "Sure", "Okay", "Go ahead", "Yes please",
            "Confirm booking", "Do it", "Lock it", "Finalize", "Sounds good", "Correct", "Right"
        ],
        "hi_en": [
            "Haan", "Haan confirm", "Book kar do", "Aage badho", "Thik hai", "Pakka", "Haan ji", "Haan jarur",
            "Sahi hai", "Haan kar do", "Bilkul", "Chalo thik hai",
            "Haa book kr do", "Haa book kar do", "Book kr do", "Kar do"
        ],
        "hi": [
            "हाँ", "पुष्टि करें", "हाँ बुक करें", "आगे बढ़ें", "ठीक है", "जरूर", "हाँ जी", "पक्का",
            "सही है", "कर दो", "बिल्कुल"
        ]
    },
    "__label__provide_patient_name": {
        "en": [
            "My name is {name}", "Name {name}", "{name}", "I am {name}", "call me {name}", "Patient name is {name}",
            "It is for {name}", "Myself {name}", "Enter name {name}"
        ],
        "hi_en": [
            "Mera naam {name} hai", "Naam {name}", "Patient ka naam {name} hai", "{name} bol raha hu",
            "Mera {name}", "Naam likho {name}"
        ],
        "hi": [
            "मेरा नाम {name} है", "नाम {name}", "रोगी का नाम {name}", "मैं {name} हूँ", "{name} बोल रहा हूँ"
        ]
    },
    "__label__provide_mobile": {
        "en": [
            "Mobile {mobile}", "My number is {mobile}", "{mobile}", "Phone {mobile}", "Call me at {mobile}",
            "Contact {mobile}", "Number {mobile}", "Here is my number {mobile}" 
        ],
        "hi_en": [
            "Mobile number {mobile}", "Number {mobile} hai", "Mera phone {mobile}", "{mobile} likho",
            "Contact number {mobile}"
        ],
        "hi": [
            "मोबाइल {mobile}", "नंबर {mobile} है", "फोन {mobile}", "संपर्क करें {mobile}", "{mobile} लिख लो"
        ]
    },
    "__label__provide_age": {
        "en": [
            "Age {age}", "I am {age} years old", "{age}", "{age} years", "My age is {age}", "Patient is {age}"
        ],
        "hi_en": [
            "Umar {age} hai", "Age {age}", "Meri age {age} hai", "{age} saal", "Me {age} ka hu"
        ],
        "hi": [
            "उम्र {age}", "मैं {age} साल का हूँ", "{age} वर्ष", "मेरी उम्र {age} है"
        ]
    },
    "__label__provide_address": {
        "en": [
            "Address {city}", "I live in {city}", "{city}", "From {city}", "My place is {city}", 
            "Address is {district}", "{district}", "Living in {city}"
        ],
        "hi_en": [
            "Pata {city} hai", "Address {city}", "Me {city} se hu", "Ghar {city} me hai", "{city} wala",
            "{district} se"
        ],
        "hi": [
            "पता {city}", "मैं {city} में रहता हूँ", "{city}", "{city} से", "मेरा घर {city} है"
        ]
    },
    "__label__provide_gender": {
        "en": ["Male", "Female", "Other", "Gender {gender}", "I am a {gender}", "Patient is {gender}"],
        "hi_en": ["Male", "Female", "Me {gender} hu", "Gender {gender} hai"],
        "hi": ["पुरुष", "महिला", "अन्य", "लिंग {gender}", "मैं {gender} हूँ"]
    },
    "__label__cancel": {
        "en": [
            "Cancel", "No", "Stop", "Abort", "Don't book", "Cancel booking", "Exit", "Quit", "Wrong", "No thanks",
            "I changed my mind", "Not now", "Later", "End chat"
        ],
        "hi_en": [
            "Cancel karo", "Nahi", "Ruko", "Band karo", "Book mat karo", "Galt ho gaya", "Nahi chahiye", "Cancel appointment",
            "Abhi nahi", "Baad me", "Rehne do"
        ],
        "hi": [
            "रद्द करें", "नहीं", "रुको", "बंद करो", "बुक न करें", "गलत है", "नहीं चाहिए", "अभी नहीं", "बाद में", "रहने दो"
        ]
    },
    "__label__ask_schedule": {
        "en": [
            # With doctor name
            "What is Dr {name}'s schedule?", "Schedule of Dr {name}", "When is Dr {name} available?",
            "Dr {name} timings", "Show me {name}'s schedule", "What are the clinic timings for Dr {name}?",
            "When can I see Dr {name}?", "Dr {name} availability", "Is Dr {name} available today?",
            "Clinic hours for {name}", "What time is Dr {name} free?", "Dr {name} OPD timings",
            "Check Dr {name}'s schedule", "Tell me Dr {name}'s timing", "{name}'s available slots",
            # Generic (no doctor name)
            "Show me the schedule", "what is the schedule", "check schedule", "schedule please",
            "Today's schedule", "tomorrow's schedule", "OPD timings", "clinic timings",
            "When is the doctor available", "availability check", "show timings",
            "What are the timings", "Doctor availability", "Check availability"
        ],
        "hi_en": [
            # With doctor name
            "Dr {name} ka schedule kya hai?", "Dr {name} ka time kya hai?", "Dr {name} kab available hai?",
            "{name} ka clinic kab khulta hai?", "Dr {name} ki timing batao", "Dr {name} kab milte hain?",
            "{name} ka schedule dikhao", "Dr {name} kaunse din milte hain?", "{name} ki OPD timing?",
            "Dr {name} aaj available hai?", "{name} ka samay kya hai?", "{name} ka schedule check karo",
            # Generic (no doctor name)
            "schedule kya hai", "schedule batao", "schedule dikhao", "aaj ka schedule",
            "kal ka schedule", "timing batao", "time kya hai", "kab available hai",
            "schedule check karo", "schedule check kro", "timing dikhao", "OPD timing batao",
            "doctor kab milenge", "clinic kab khulta hai", "availability batao",
            "pahle schedule batao", "pahle timing check karo", "samay kya hai",
            "schedule aur timing", "time check karo"
        ],
        "hi": [
            # With doctor name
            "डॉ {name} का शेड्यूल क्या है?", "डॉ {name} कब उपलब्ध हैं?", "डॉ {name} की टाइमिंग बताओ",
            "{name} का क्लिनिक कब खुलता है?", "डॉ {name} कब मिलते हैं?", "डॉ {name} का समय क्या है?",
            "{name} की ओपीडी टाइमिंग?", "डॉ {name} आज उपलब्ध हैं?",
            # Generic (no doctor name)
            "शेड्यूल क्या है", "शेड्यूल बताओ", "शेड्यूल दिखाओ", "आज का शेड्यूल",
            "कल का शेड्यूल", "टाइमिंग बताओ", "समय क्या है", "कब उपलब्ध हैं",
            "शेड्यूल चेक करो", "ओपीडी टाइमिंग", "डॉक्टर कब मिलेंगे"
        ]
    },
    "__label__fallback": {
        "en": [
            "What?", "I don't understand", "Random gibberish", "xyz", "foobar", "blah blah", "Not sure", "Confused", "Who are you?",
            "What is the weather?", "Tell me a joke", "Cricket score", "News", "Politics", "Movie"
        ],
        "hi_en": [
            "Kya?", "Samajh nahi aaya", "Kuch bhi", "Ye kya hai", "Pata nahi", "Mausam kaisa hai?", "Joke sunao"
        ],
        "hi": [
            "क्या?", "समझ नहीं आया", "कुछ भी", "यह क्या है", "पता नहीं", "मौसम", "समाचार"
        ]
    }
}

numbers = [str(i) for i in range(1, 10)]
ordinals = {"1": "first", "2": "second", "3": "third", "4": "fourth", "5": "fifth"}

def generate_sentence(template):
    s = template
    if "{name}" in s:
        s = s.replace("{name}", random.choice(doctors))
    if "{hosp}" in s:
        s = s.replace("{hosp}", random.choice(hospitals))
    if "{city}" in s:
        s = s.replace("{city}", random.choice(cities))
    if "{district}" in s:
        s = s.replace("{district}", random.choice(districts))
    if "{age}" in s:
        s = s.replace("{age}", str(random.randint(18, 90)))
    if "{mobile}" in s:
        s = s.replace("{mobile}", str(random.randint(7000000000, 9999999999)))
    if "{gender}" in s:
        s = s.replace("{gender}", random.choice(["Male", "Female"]))
    if "{relation}" in s:
        s = s.replace("{relation}", random.choice(relations))
    if "{n}" in s:
        n = random.choice(numbers)
        s = s.replace("{n}", n)
        # Try to map ordinal if exists for english
        if "{nth}" in s:
             s = s.replace("{nth}", ordinals.get(n, n+"th"))
    
    return s

if __name__ == "__main__":
    dataset = []
    
    # Generate data
    for label, langs in intents.items():
        for lang, templates in langs.items():
            # MASSIVE SCALE: 300 iterations per template group
            # This will result in (11 intents) * (3 languages) * 300 ~ 9,900 lines (minus some logic diffs)
            # Actually it's (11 * 3) groups, roughly 33 groups. 33 * 300 ~ 10,000 lines.
            iterations = 200 # 200 * 33 = ~6600 lines + existing templates
            
            for _ in range(iterations):
                 t = random.choice(templates)
                 sent = generate_sentence(t)
                 dataset.append((label, sent))
                 # Also add exact template if it has no variables once
                 if "{" not in t and random.random() < 0.1: # Only add duplicates occasionally
                     dataset.append((label, t))

    # Add specific hardcoded examples to ensure coverage of existing data logic
    existing_lines = []
    try:
        with open("train.txt", "r") as f:
            existing_lines = f.readlines()
    except FileNotFoundError:
        pass

    for line in existing_lines:
        if line.strip():
            parts = line.strip().split(" ", 1)
            if len(parts) == 2:
                dataset.append((parts[0], parts[1]))

    # Shuffle and deduplicate
    unique_data = list(set(dataset))
    random.shuffle(unique_data)

    # Write train.txt
    with open("train.txt", "w") as f:
        for label, text in unique_data:
            f.write(f"{label} {text}\n")

    # Write train.csv
    with open("train.csv", "w", newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["text", "label"]) # Header
        for label, text in unique_data:
            clean_label = label.replace("__label__", "")
            writer.writerow([text, clean_label])

    print(f"Generated {len(unique_data)} lines of training data.")
