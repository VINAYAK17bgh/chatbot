import os
import pandas as pd
import requests

def download_file(url, dest_path):
    print(f"Downloading {url} to {dest_path}...")
    response = requests.get(url, stream=True)
    if response.status_code == 200:
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with open(dest_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=1024):
                if chunk:
                    f.write(chunk)
        print("Download complete.")
    else:
        raise Exception(f"Failed to download. Status code: {response.status_code}")

def main():
    # URL of Kaggle Twitter Entity Sentiment Analysis training set
    url = "https://raw.githubusercontent.com/imverma/Twitter-Sentiment-Analysis/master/twitter_training.csv"
    dest_dir = "dataset"
    raw_path = os.path.join(dest_dir, "raw_twitter_training.csv")
    cleaned_path = os.path.join(dest_dir, "twitter_40k.csv")
    
    # Download
    if not os.path.exists(raw_path):
        download_file(url, raw_path)
    else:
        print("Raw training file already exists locally.")
    
    # Process
    print("Processing and sampling dataset...")
    # Read without header
    df = pd.read_csv(raw_path, header=None, names=["Tweet_ID", "Entity", "Sentiment", "Text"])
    
    # Drop rows with empty Text or Sentiment
    df = df.dropna(subset=["Text", "Sentiment"])
    
    # Inspect shape
    print(f"Loaded {df.shape[0]} rows.")
    
    # Map sentiments: Positive, Negative, Neutral, Irrelevant. Map Irrelevant to Neutral
    df['Sentiment'] = df['Sentiment'].replace({'Irrelevant': 'Neutral'})
    
    # Check sentiment distribution
    print("Sentiment distribution before sampling:")
    print(df['Sentiment'].value_counts())
    
    # Check unique values
    unique_sentiments = df['Sentiment'].unique()
    print("Unique sentiments:", unique_sentiments)
    
    # Target size: 40,000
    # Let's perform a random sample of 40,000 rows
    if len(df) > 40000:
        df_sampled = df.sample(n=40000, random_state=42).reset_index(drop=True)
    else:
        df_sampled = df
        
    print(f"Sampled dataset size: {df_sampled.shape[0]} rows.")
    print("Sampled Sentiment distribution:")
    print(df_sampled['Sentiment'].value_counts())
    
    # Keep only Sentiments and Cleaned text columns for final dataset
    df_final = df_sampled[["Tweet_ID", "Entity", "Sentiment", "Text"]]
    df_final.to_csv(cleaned_path, index=False)
    print(f"Saved cleaned and sampled dataset to {cleaned_path}")

if __name__ == "__main__":
    main()
