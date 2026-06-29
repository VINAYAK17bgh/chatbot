import os
import pickle
import random
import numpy as np
from preprocessing import preprocess_text

# Load model and vectorizer
MODEL_PATH = "model.pkl"
VECTORIZER_PATH = "vectorizer.pkl"

class SentimentChatbot:
    def __init__(self):
        self.model = None
        self.vectorizer = None
        self.load_model()
        
        # In-memory session store (dictionary mapping session_id -> session_history)
        self.sessions = {}
        
        # Detailed templates to ensure variety and keep reactions conversational
        self.templates = {
            'Positive': [
                "That's wonderful to hear! 😊 Keep up that fantastic energy. What else has been going well for you today?",
                "Awesome! I love the positive mindset. 🌟 Keep pushing forward—you're doing great!",
                "That is excellent! 🎉 Your positive attitude is contagious. What inspired this great mood?",
                "Fabulous! Reading this made me smile. 😊 I hope this positive streak continues for you! What's next on your agenda?",
                "That's the spirit! 🚀 Keep that positive momentum going. You're doing an amazing job!"
            ],
            'Negative': [
                "I'm really sorry you're feeling this way. 😞 Remember that it's okay to have tough days. How can I help or support you right now?",
                "I hear you, and I'm here for you. 😐 Tough times don't last, but tough people do. Would you like to talk it out or focus on something else?",
                "That sounds really challenging. 😞 Please be kind to yourself today. Is there anything specific I can help you process or brainstorm solutions for?",
                "I'm sending positive thoughts your way. 💖 It's perfectly fine to take a breeder and step back when things get overwhelming. What's one small thing that might help you feel a bit better?",
                "I'm sorry to hear that. 😢 It sounds really frustrating. Remember, you don't have to carry it all alone. Would you like to chat about it?"
            ],
            'Neutral': [
                "I see. 😐 That's interesting! Can you tell me a bit more about that?",
                "Got it. 👍 How do you feel about it in general, or is it just something on your mind?",
                "Fair enough! 😐 What do you think the next step should be?",
                "Alright! Thanks for sharing. 😐 How does that affect your plans for the rest of the day?",
                "Neutral grounds! 😐 I'd love to hear more details if you're willing to share. What led to this?"
            ]
        }
        
        # Context-dependent templates for consecutive sentiments
        self.consecutive_negatives = [
            "I've noticed things have been really heavy for you recently. 😞 Please take a slow breath. I am here to listen whenever you're ready to share. No pressure at all.",
            "It seems like you've had a streak of challenging moments lately. 💔 I really want to support you. Would you like some suggestions for relaxing or just a friendly ear?",
            "You seem to be going through a really rough patch. 😞 I'm here for you. Do you want to try a quick mindfulness break or talk through some solutions?"
        ]
        
        self.consecutive_positives = [
            "You are absolutely glowing with positivity today! 🌟 It's so inspiring to see. What's the secret to this amazing streak?",
            "Another positive moment! 🎉 You're on an absolute roll. I'm cheering you on. What other goal are we tackling next?",
            "This double-dose of good vibes is awesome! 🚀 Keep shining bright, your energy is truly making a difference!"
        ]

    def load_model(self):
        if os.path.exists(MODEL_PATH) and os.path.exists(VECTORIZER_PATH):
            with open(MODEL_PATH, 'rb') as f:
                self.model = pickle.load(f)
            with open(VECTORIZER_PATH, 'rb') as f:
                self.vectorizer = pickle.load(f)
            print("Chatbot model and vectorizer loaded successfully.")
        else:
            print("Warning: Model or Vectorizer file not found. Chatbot running in dummy mode.")

    def predict_sentiment(self, text):
        """
        Predicts sentiment and returns (sentiment_label, confidence_score)
        """
        if self.model is None or self.vectorizer is None:
            # Fallback dummy prediction if model files don't exist
            return "Neutral", 0.50
        
        preprocessed = preprocess_text(text)
        if not preprocessed.strip():
            # If text is empty after preprocessing, default to neutral
            return "Neutral", 0.50
            
        vectorized = self.vectorizer.transform([preprocessed])
        
        # Check if the model has decision_function (LinearSVC) or predict_proba (LogisticRegression/Bayes)
        if hasattr(self.model, "predict_proba"):
            probs = self.model.predict_proba(vectorized)[0]
            label_idx = np.argmax(probs)
            confidence = float(probs[label_idx])
        elif hasattr(self.model, "decision_function"):
            scores = self.model.decision_function(vectorized)[0]
            # Convert decision boundary scores to probability using softmax
            exp_scores = np.exp(scores - np.max(scores))
            probs = exp_scores / exp_scores.sum()
            label_idx = np.argmax(probs)
            confidence = float(probs[label_idx])
        else:
            # Fallback
            pred = self.model.predict(vectorized)[0]
            label_idx = int(pred)
            confidence = 1.0

        # Mapping label index back to string labels
        # Model was trained with Negative=0, Neutral=1, Positive=2
        idx_to_label = {0: 'Negative', 1: 'Neutral', 2: 'Positive'}
        sentiment = idx_to_label.get(label_idx, 'Neutral')
        
        return sentiment, confidence

    def get_session_history(self, session_id):
        """
        Returns the conversation history for a given session.
        Initializes it if it doesn't exist.
        """
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                'messages': [],       # list of dicts: {'role': 'user'/'bot', 'text': '', 'sentiment': '...', 'confidence': ...}
                'sentiments': [],     # List of predicted sentiments for user messages
                'last_replies': []    # List of indices/responses used to avoid repeating
            }
        return self.sessions[session_id]

    def clear_session(self, session_id):
        if session_id in self.sessions:
            del self.sessions[session_id]

    def get_response(self, text, session_id="default"):
        """
        Predicts the sentiment of the user message, updates history, 
        and extracts/generates an appropriate response.
        """
        sentiment, confidence = self.predict_sentiment(text)
        
        # Get or initialize history
        history = self.get_session_history(session_id)
        
        # Append user message
        user_msg = {
            'role': 'user',
            'text': text,
            'sentiment': sentiment,
            'confidence': confidence
        }
        history['messages'].append(user_msg)
        history['sentiments'].append(sentiment)
        
        # Determine the response based on status and context
        recent_sentiments = history['sentiments'][-2:]  # Last 2 sentiments
        
        response_text = ""
        # Context checks:
        if len(recent_sentiments) >= 2 and all(s == 'Negative' for s in recent_sentiments):
            # Consecutive negatives
            response_text = random.choice(self.consecutive_negatives)
        elif len(recent_sentiments) >= 2 and all(s == 'Positive' for s in recent_sentiments):
            # Consecutive positives
            response_text = random.choice(self.consecutive_positives)
        else:
            # Standalone sentiment replies. Prevent repeating recent templates.
            available_replies = self.templates[sentiment]
            
            # Filter replies that were recently used in this session (last 2 replies)
            recent_replies = history['last_replies'][-2:]
            filtered_replies = [r for r in available_replies if r not in recent_replies]
            
            if not filtered_replies:
                filtered_replies = available_replies  # Fallback if all were used
                
            response_text = random.choice(filtered_replies)
            
        # Log response in context history
        history['last_replies'].append(response_text)
        
        # Limit stored arrays to avoid memory growth in long sessions
        if len(history['last_replies']) > 15:
            history['last_replies'] = history['last_replies'][-15:]
        if len(history['sentiments']) > 15:
            history['sentiments'] = history['sentiments'][-15:]
            
        bot_msg = {
            'role': 'bot',
            'text': response_text,
            'sentiment': sentiment,
            'confidence': confidence
        }
        history['messages'].append(bot_msg)
        
        return {
            'reply': response_text,
            'sentiment': sentiment,
            'confidence': round(confidence * 100, 2)
        }

if __name__ == "__main__":
    # Quick test
    bot = SentimentChatbot()
    test_user_inputs = [
        "I am so incredibly happy, today is a beautiful day!",
        "Life is so exciting lately, I succeeded in my projects!",
        "That is fine I guess, normal stuff.",
        "I am having a terrible day, everything is going wrong.",
        "It is just so draining, I can't do this anymore."
    ]
    
    print("\nSimulating Chat Session:")
    for text in test_user_inputs:
        print(f"\nUser: {text}")
        res = bot.get_response(text, session_id="test_session")
        print(f"Bot Predicted: {res['sentiment']} ({res['confidence']:.2f}%)")
        print(f"Bot Response: {res['reply']}")
