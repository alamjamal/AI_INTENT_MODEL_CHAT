import fasttext

# Train the model
model = fasttext.train_supervised(
    input="train.txt",      # Your dataset file
    epoch=50,               # More epochs for better accuracy
    lr=1.0,                 # Learning rate
    wordNgrams=2,           # Helps with word combinations in Hinglish
    dim=100,                # Embedding dimension
    loss='softmax'          # For multi-class
)

# Save the model
model.save_model("intent_model.bin")

# Test it
predicted = model.predict("मुझे डॉक्टर राजेश से अपॉइंटमेंट चाहिए")  # Example input
print(predicted)  # Output: (('__label__provide_doctor_name',), array([0.95...]))
