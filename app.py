import os
import json
import csv
from datetime import datetime
import pandas as pd
from flask import Flask, request, jsonify, render_template, send_file
from wordcloud import WordCloud
from chatbot import SentimentChatbot
from preprocessing import clean_text, preprocess_text

app = Flask(__name__)
chatbot = SentimentChatbot()

# Constants
HISTORY_FILE = os.path.join("dataset", "history_log.csv")
TEMP_PREDICTION_FILE = os.path.join("dataset", "temp_prediction.csv")
WORDCLOUD_DIR = os.path.join("static", "images")
os.makedirs(WORDCLOUD_DIR, exist_ok=True)
os.makedirs("templates", exist_ok=True)
os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)

# Initialize history log file if it doesn't exist
if not os.path.exists(HISTORY_FILE):
    os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
    with open(HISTORY_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Timestamp", "Session_ID", "Role", "Message", "Sentiment", "Confidence"])

def log_message(session_id, role, message, sentiment, confidence):
    """
    Append a single message to history log file.
    """
    timestamp = datetime.now().isoformat()
    with open(HISTORY_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([timestamp, session_id, role, message, sentiment, confidence])

def generate_default_wordclouds():
    """
    Generates word cloud files if they do not exist, using training dataset
    to make sure the dashboard is immediately populated with beautiful charts.
    """
    pos_path = os.path.join(WORDCLOUD_DIR, "wordcloud_positive.png")
    neg_path = os.path.join(WORDCLOUD_DIR, "wordcloud_negative.png")
    
    if os.path.exists(pos_path) and os.path.exists(neg_path):
        return
        
    training_data_path = os.path.join("dataset", "twitter_40k_preprocessed.csv")
    if not os.path.exists(training_data_path):
        training_data_path = os.path.join("dataset", "twitter_40k.csv")
        
    if os.path.exists(training_data_path):
        print("Generating initial word clouds from dataset...")
        df = pd.read_csv(training_data_path)
        # Identify columns
        text_col = 'Preprocessed_Text' if 'Preprocessed_Text' in df.columns else 'Text'
        
        # Positive and Negative texts
        pos_text = " ".join(df[df['Sentiment'] == 'Positive'][text_col].dropna().astype(str).tolist()[:5000])
        neg_text = " ".join(df[df['Sentiment'] == 'Negative'][text_col].dropna().astype(str).tolist()[:5000])
        
        # Wordcloud helper
        def make_cloud(text, path, colormap):
            if not text.strip():
                text = "happy positive nice great good" if colormap == "Greens" else "bad sad negative angry hate"
            wc = WordCloud(width=800, height=400, background_color="white", max_words=100, colormap=colormap)
            wc.generate(text)
            wc.to_file(path)
            
        make_cloud(pos_text, pos_path, "Greens")
        make_cloud(neg_text, neg_path, "Reds")
        print("Initial word clouds generated.")
    else:
        print("Warning: No dataset found to generate initial word clouds.")

# Try to pre-gen wordclouds on startup
try:
    generate_default_wordclouds()
except Exception as e:
    print(f"Error generating wordclouds on startup: {e}")

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json or {}
    message = data.get("message", "").strip()
    session_id = data.get("session_id", "default").strip()
    
    if not message:
        return jsonify({"error": "Empty message"}), 400
        
    # Get prediction and bot response
    res = chatbot.get_response(message, session_id=session_id)
    
    # Log user message and bot response
    log_message(session_id, "user", message, res['sentiment'], res['confidence'])
    log_message(session_id, "bot", res['reply'], res['sentiment'], res['confidence'])
    
    return jsonify(res)

@app.route('/api/clear', methods=['POST'])
def clear_chat():
    data = request.json or {}
    session_id = data.get("session_id", "default").strip()
    chatbot.clear_session(session_id)
    return jsonify({"status": "success", "message": f"Session {session_id} context cleared."})

@app.route('/api/search', methods=['GET'])
def search_history():
    query = request.args.get('q', '').lower().strip()
    if not query:
        return jsonify([])
        
    results = []
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if query in row['Message'].lower():
                    results.append({
                        'timestamp': row['Timestamp'],
                        'session_id': row['Session_ID'],
                        'role': row['Role'],
                        'message': row['Message'],
                        'sentiment': row['Sentiment'],
                        'confidence': float(row['Confidence']) if row['Confidence'] else 0
                    })
    return jsonify(results)

@app.route('/api/upload', methods=['POST'])
def upload_csv():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "Empty filename"}), 400
        
    if not file.filename.endswith('.csv'):
        return jsonify({"error": "File must be a CSV"}), 400
        
    try:
        df = pd.read_csv(file)
        
        # Look for a text column: 'text', 'tweet', 'message', or first string column
        text_col = None
        for col in df.columns:
            if col.lower() in ['text', 'tweet', 'message', 'tweet_text', 'content']:
                text_col = col
                break
        if text_col is None:
            # Fallback to the first column
            text_col = df.columns[0]
            
        print(f"Uploading and predicting on column: {text_col}")
        
        # Predict sentiments for each row
        results = []
        sentiments = []
        confidences = []
        
        for text in df[text_col].astype(str):
            sent, conf = chatbot.predict_sentiment(text)
            sentiments.append(sent)
            confidences.append(round(conf * 100, 2))
            
        df['Predicted_Sentiment'] = sentiments
        df['Confidence_Percent'] = confidences
        
        # Save to temp download path
        df.to_csv(TEMP_PREDICTION_FILE, index=False)
        
        # Compile response preview (first 10 records)
        preview_data = df.head(10).to_dict(orient='records')
        
        stats = {
            'total': len(df),
            'sentiment_counts': df['Predicted_Sentiment'].value_counts().to_dict(),
            'preview': preview_data
        }
        
        # Also log batch analytics counts to history table under "batch_upload" session
        for _, row in df.iterrows():
            log_message("batch_upload", "user_batch", str(row[text_col]), row['Predicted_Sentiment'], row['Confidence_Percent'])
            
        return jsonify(stats)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to process CSV file: {str(e)}"}), 500

@app.route('/api/download', methods=['GET'])
def download_predictions():
    if os.path.exists(TEMP_PREDICTION_FILE):
        return send_file(TEMP_PREDICTION_FILE, as_attachment=True, download_name="sentiment_predictions.csv", mimetype="text/csv")
    else:
        return jsonify({"error": "No predictions found to download. Upload a CSV first."}), 404

@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    data = {
        'total_conversations': 0,
        'total_messages': 0,
        'sentiment_distribution': {'Positive': 0, 'Neutral': 0, 'Negative': 0},
        'frequent_words': {'Positive': [], 'Negative': []},
        'model_comparison': {}
    }
    
    # Load history stats
    if os.path.exists(HISTORY_FILE):
        df_hist = pd.read_csv(HISTORY_FILE)
        
        # Exclude batch runs from normal conversation stats if desired, or include them
        # Let's count sessions. Exclude 'batch_upload' from conversation count but keep messages
        sessions = df_hist[df_hist['Session_ID'] != 'batch_upload']['Session_ID'].unique()
        data['total_conversations'] = len(sessions)
        data['total_messages'] = len(df_hist)
        
        # Re-tally sentiments
        counts = df_hist['Sentiment'].value_counts()
        for sent in ['Positive', 'Neutral', 'Negative']:
            data['sentiment_distribution'][sent] = int(counts.get(sent, 0))
            
        # Get word frequencies from user messages
        user_msgs = df_hist[df_hist['Role'] == 'user']
        if len(user_msgs) > 0:
            for sentiment in ['Positive', 'Negative']:
                sent_msgs = user_msgs[user_msgs['Sentiment'] == sentiment]['Message'].dropna().astype(str)
                words = []
                for msg in sent_msgs:
                    cleaned = preprocess_text(msg)
                    words.extend(cleaned.split())
                if words:
                    freq = pd.Series(words).value_counts().head(10).to_dict()
                    # convert to format: [{"word": w, "count": c}, ...]
                    data['frequent_words'][sentiment] = [{"word": k, "count": int(v)} for k, v in freq.items()]

    # If frequent word counts are empty (e.g. no messages yet), fall back to dataset defaults
    for sentiment in ['Positive', 'Negative']:
        if not data['frequent_words'][sentiment]:
            training_data_path = os.path.join("dataset", "twitter_40k_preprocessed.csv")
            if os.path.exists(training_data_path):
                df = pd.read_csv(training_data_path)
                text_col = 'Preprocessed_Text' if 'Preprocessed_Text' in df.columns else 'Text'
                subset = df[df['Sentiment'] == sentiment][text_col].dropna().astype(str).tolist()[:2000]
                words = []
                for t in subset:
                    words.extend(t.split())
                if words:
                    freq = pd.Series(words).value_counts().head(10).to_dict()
                    data['frequent_words'][sentiment] = [{"word": k, "count": int(v)} for k, v in freq.items()]

    # Load model performance comparisons
    metrics_path = "model_comparison.json"
    if os.path.exists(metrics_path):
        with open(metrics_path, 'r') as f:
            data['model_comparison'] = json.load(f)
            
    return jsonify(data)

if __name__ == '__main__':
    # Add a fallback for templates/index.html to look nice if not generated
    app.run(debug=True, port=5000)
