import os
import json
import pickle
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report

from preprocessing import preprocess_text

def main():
    cleaned_path = os.path.join("dataset", "twitter_40k.csv")
    preprocessed_path = os.path.join("dataset", "twitter_40k_preprocessed.csv")
    
    if not os.path.exists(cleaned_path):
        print(f"Error: {cleaned_path} does not exist. Please run download_dataset.py first.")
        return

    # Load preprocessed data if cached, otherwise create it
    if os.path.exists(preprocessed_path):
        print("Loading cached preprocessed dataset...")
        df = pd.read_csv(preprocessed_path)
        # Handle nan values that might appear after preprocessing (e.g. empty texts)
        df['Preprocessed_Text'] = df['Preprocessed_Text'].fillna("")
    else:
        print("Preprocessing dataset (this may take a minute)...")
        df = pd.read_csv(cleaned_path)
        df['Preprocessed_Text'] = df['Text'].apply(preprocess_text)
        df.to_csv(preprocessed_path, index=False)
        print(f"Cached preprocessed dataset to {preprocessed_path}")

    # Drop any row where Preprocessed_Text is empty (might happen if text was only URLs/punctuation)
    # But keep at least some text or just fillna
    df['Preprocessed_Text'] = df['Preprocessed_Text'].fillna("")
    
    # Map labels to numeric codes: Negative=0, Neutral=1, Positive=2
    label_map = {'Negative': 0, 'Neutral': 1, 'Positive': 2}
    df['Label'] = df['Sentiment'].map(label_map)
    
    # Check for NaN labels (in case some invalid labels existed)
    df = df.dropna(subset=['Label'])
    df['Label'] = df['Label'].astype(int)
    
    print("Preprocessed Sentiment distribution:")
    print(df['Sentiment'].value_counts())
    
    # Split dataset
    X_train_raw, X_test_raw, y_train, y_test = train_test_split(
        df['Preprocessed_Text'], df['Label'], test_size=0.2, random_state=42, stratify=df['Label']
    )
    
    print(f"Training set size: {len(X_train_raw)}, Testing set size: {len(X_test_raw)}")
    
    # Vectorizer
    print("Vectorizing text using TF-IDF...")
    vectorizer = TfidfVectorizer(max_features=10000, ngram_range=(1, 2))
    X_train = vectorizer.fit_transform(X_train_raw)
    X_test = vectorizer.transform(X_test_raw)
    
    # Define models
    # Note: Using LinearSVC because SVC with kernel='rbf' is extremely slow on large datasets.
    # LinearSVC is efficient and highly accurate for text classification tf-idf.
    models = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Multinomial Naive Bayes": MultinomialNB(),
        "Support Vector Machine (Linear)": LinearSVC(random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=100, max_depth=50, random_state=42, n_jobs=-1)
    }
    
    results = {}
    best_f1 = -1
    best_model_name = None
    best_model_obj = None
    
    for name, clf in models.items():
        print(f"\nTraining {name}...")
        clf.fit(X_train, y_train)
        
        # Predict
        y_pred = clf.predict(X_test)
        
        # Metrics
        acc = accuracy_score(y_test, y_pred)
        precision, recall, f1, _ = precision_recall_fscore_support(y_test, y_pred, average='macro')
        
        print(f"{name} Results:")
        print(f"  Accuracy:  {acc:.4f}")
        print(f"  Precision: {precision:.4f}")
        print(f"  Recall:    {recall:.4f}")
        print(f"  F1-Score:  {f1:.4f}")
        print("\nClassification Report:")
        print(classification_report(y_test, y_pred, target_names=['Negative', 'Neutral', 'Positive']))
        
        # Save results
        results[name] = {
            "accuracy": round(acc, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4)
        }
        
        # Select best model based on F1-score
        if f1 > best_f1:
            best_f1 = f1
            best_model_name = name
            best_model_obj = clf
            
    print(f"\nBest performing model: {best_model_name} (F1-score: {best_f1:.4f})")
    
    # Save the best model and vectorizer
    model_path = "model.pkl"
    vectorizer_path = "vectorizer.pkl"
    metrics_path = "model_comparison.json"
    
    with open(model_path, 'wb') as f:
        pickle.dump(best_model_obj, f)
    with open(vectorizer_path, 'wb') as f:
        pickle.dump(vectorizer, f)
        
    print(f"Saved best model to '{model_path}'")
    print(f"Saved vectorizer to '{vectorizer_path}'")
    
    # Save training comparison summary to metadata file for the app dashboard
    comparison_meta = {
        "best_model": best_model_name,
        "metrics": results
    }
    with open(metrics_path, 'w') as f:
        json.dump(comparison_meta, f, indent=4)
    print(f"Saved model comparison metrics to '{metrics_path}'")

if __name__ == "__main__":
    # Import MultinomialNB inside main or import correctly
    from sklearn.naive_bayes import MultinomialNB
    main()
