# Twitter Sentiment Analysis Chatbot & Analytics Dashboard

A modern, real-time AI-powered chatbot that analyzes the sentiment of user messages and responds with tailored emoji badges and conversational prompts. Includes a complete machine learning model training pipeline, dark/light mode toggle, message search, and a beautiful analytics dashboard with Chart.js charts and word clouds.

## Project Structure
```
chatbot/
├── app.py                       # Flask server and API endpoints
├── train_model.py               # Model training, comparison and save pipeline
├── chatbot.py                   # Chatbot class with sentiment-aware response logic
├── preprocessing.py             # NLP pipeline (Regex cleanup, tokenizers, lemmatizers)
├── download_dataset.py           # Fetching and sampling Twitter training dataset (40k)
├── requirements.txt             # Python packages
├── README.md                    # Documentation
├── model_comparison.json        # Compiled classifier performance metrics
├── model.pkl                    # The trained model (linear SVM)
├── vectorizer.pkl               # TF-IDF vectorizer
├── dataset/                     # Local CSV files
│   ├── twitter_40k.csv          # Sampled dataset
│   ├── twitter_40k_preprocessed.csv # Cached preprocessed dataset
│   └── history_log.csv          # User chat interaction logs
├── static/
│   ├── css/styles.css           # Premium vanilla CSS styling variables
│   ├── js/chat.js               # Frontend event handler (Chat rendering + API fetchers)
│   └── images/                  # Stored Word Cloud images (positive/negative)
└── templates/
    ├── index.html               # Main Chat UI html template
    └── dashboard.html           # Analytics Dashboard html template
```

## Tech Stack
*   **Backend:** Python 3, Flask
*   **NLP & ML:** scikit-learn, pandas, numpy, NLTK, wordcloud, matplotlib
*   **Frontend:** HTML5, Premium Vanilla CSS, JavaScript (ES6+), Chart.js, FontAwesome

## Installation & Setup

1.  Clone or navigate to the project directory:
    ```bash
    cd C:\Users\Dell\.gemini\antigravity\scratch\sentiment_chatbot
    ```

2.  Install Python dependencies:
    ```bash
    pip install -r requirements.txt
    ```

3.  Download and sample the dataset:
    This script downloads the raw Twitter Entity Sentiment training dataset from GitHub and samples a balanced set of 40,000 tweets.
    ```bash
    python download_dataset.py
    ```

4.  Train and compare models:
    This runs the TF-IDF feature extraction, trains and compares Logistic Regression, Naive Bayes, Linear Support Vector Machine (SVM), and Random Forest. Saves the best-performing model to `model.pkl` and `vectorizer.pkl`.
    ```bash
    python train_model.py
    ```

5.  Run the Flask Application:
    ```bash
    python app.py
    ```
    Open your browser and navigate to: `http://127.0.0.1:5000`

## Features

### Chat interface
*   **Real-time Analysis:** Every user tweet/comment is automatically classified into **Positive (Green 😊)**, **Neutral (Blue 😐)**, or **Negative (Red 😞)** with confidence percentage.
*   **Smart Personality Mapping:** Chatbot adapts conversation tone to match the user's emotion (comforting empathetically for negative feelings, cheering positive inputs, or asking follow-up questions for neutral statements).
*   **Dark Mode / Light Mode:** Fully cohesive dark/light UI transition toggled in the sidebar.
*   **Clear Chat & Search:** Reset the conversation or query/search past conversation logs.

### Analytics Dashboard
*   **Insights:** View overall session metrics like total conversations, total message count, and positive vs. negative distributions.
*   **Charts:** Interactive Chart.js doughnut chart detailing sentiment allocations.
*   **Word Clouds:** Direct visual display of dominant positive and negative vocabulary words.
*   **Model Comparison:** Performance grid comparing Accuracy, Precision, Recall, and F1-score across all 4 trained classifers.
*   **CSV Batch Predict:** Drop or choose a CSV file with full columns of tweets to analyze sentiments concurrently. View a scrollable table preview of predictions, and download the full results as a CSV (`sentiment_predictions.csv`).

## REST API Endpoints
*   `POST /api/chat` - Predict message sentiment and return tailored conversation response.
*   `POST /api/clear` - Wipe memory history for a session.
*   `GET /api/search?q=<query>` - Retrieve past messages matching a substring search.
*   `POST /api/upload` - Accept a CSV, inspect the text column, run predictions, and save values for download.
*   `GET /api/download` - Retrieve output CSV sheet predicting the uploaded file.
*   `GET /api/analytics` - Compile chatbot statistics, frequent word tables, and classifier models comparison.
