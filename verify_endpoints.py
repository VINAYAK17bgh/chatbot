import requests
import json
import os

BASE_URL = "http://127.0.0.1:5000"

def test_chat():
    print("\n--- Testing /api/chat ---")
    test_cases = [
        "I love this chatbot! It is incredibly helpful and makes me so happy! 😊",
        "Today is Tuesday. I will go for a walk at 5 PM.",
        "I hate this, it is raw frustration and absolutely terrible. I feel so sad and disappointed. 😞",
    ]
    
    for text in test_cases:
        payload = {"message": text, "session_id": "api_test_session"}
        res = requests.post(f"{BASE_URL}/api/chat", json=payload)
        dd = res.json()
        print(f"Input: {text}")
        print(f"Response: {res.status_code}")
        print(f"Predicted Sentiment: {dd.get('sentiment')} ({dd.get('confidence')}%)")
        print(f"Reply: {dd.get('reply')}\n")

def test_analytics():
    print("--- Testing /api/analytics ---")
    res = requests.get(f"{BASE_URL}/api/analytics")
    print(f"Response: {res.status_code}")
    dd = res.json()
    print("Conversations count:", dd.get("total_conversations"))
    print("Messages count:", dd.get("total_messages"))
    print("Sentiment distribution:", dd.get("sentiment_distribution"))
    print("Top words:", dd.get("frequent_words"))
    print("Best Model in Comparison:", dd.get("model_comparison", {}).get("best_model"))
    print()

def test_search():
    print("--- Testing /api/search ---")
    res = requests.get(f"{BASE_URL}/api/search?q=happy")
    print(f"Response: {res.status_code}")
    results = res.json()
    print(f"Search results for 'happy' (Total {len(results)}):")
    for r in results[:3]:
        print(f"  [{r['role']}] {r['message']} --> {r['sentiment']}")
    print()

def test_csv_upload_download():
    print("--- Testing /api/upload & /api/download ---")
    csv_path = os.path.join("dataset", "test_tweets.csv")
    if not os.path.exists(csv_path):
        print(f"Error: {csv_path} does not exist. Cannot test CSV upload.")
        return
        
    with open(csv_path, 'rb') as f:
        files = {'file': ('test_tweets.csv', f, 'text/csv')}
        res = requests.post(f"{BASE_URL}/api/upload", files=files)
        
    print(f"Upload Response: {res.status_code}")
    if res.status_code == 200:
        dd = res.json()
        print(f"Total processed in CSV: {dd['total']}")
        print("Sentiment counts in CSV batch:")
        print(dd['sentiment_counts'])
        print("Preview:")
        for r in dd['preview'][:3]:
            # Print text and prediction
            txt_key = [k for k in r.keys() if k not in ['Predicted_Sentiment', 'Confidence_Percent']][0]
            print(f"  {r[txt_key][:60]}... -> {r['Predicted_Sentiment']}")
        
        # Test download
        download_res = requests.get(f"{BASE_URL}/api/download")
        print(f"Download Response: {download_res.status_code}")
        if download_res.status_code == 200:
            print("Successfully verified download of CSV predictions.")
        else:
            print("Failed to download predicted CSV.")
    else:
        print("Upload failed:", res.text)
    print()

if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    try:
        # Check if server is running
        requests.get(BASE_URL)
        test_chat()
        test_analytics()
        test_search()
        test_csv_upload_download()
    except Exception as e:
        import traceback
        traceback.print_exc()
