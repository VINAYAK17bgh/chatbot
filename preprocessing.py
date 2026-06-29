import re
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer

# Automatically download NLTK data if not present
def download_nltk_data():
    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        nltk.download('punkt', quiet=True)
    try:
        nltk.data.find('tokenizers/punkt_tab')
    except LookupError:
        nltk.download('punkt_tab', quiet=True)
    try:
        nltk.data.find('corpora/stopwords')
    except LookupError:
        nltk.download('stopwords', quiet=True)
    try:
        nltk.data.find('corpora/wordnet')
    except LookupError:
        nltk.download('wordnet', quiet=True)
    try:
        nltk.data.find('corpora/omw-1.4')
    except LookupError:
        nltk.download('omw-1.4', quiet=True)

# Run once during import
download_nltk_data()

# Instantiate Stopwords and Lemmatizer
stop_words = set(stopwords.words('english'))
lemmatizer = WordNetLemmatizer()

def clean_text(text):
    """
    Cleans raw text by performing:
    - Lowercase conversion
    - Removing URLs
    - Removing @mentions
    - Removing hashtags
    - Removing punctuation
    - Removing emojis and non-ASCII characters
    """
    if not isinstance(text, str):
        return ""
    
    # 1. Lowercase conversion
    text = text.lower()
    
    # 2. Remove URLs
    text = re.sub(r"https?://\S+|www\.\S+", "", text)
    
    # 3. Remove @mentions
    text = re.sub(r"@\w+", "", text)
    
    # 4. Remove hashtags
    text = re.sub(r"#\w+", "", text)
    
    # 5. Remove emojis and non-ASCII characters
    text = re.sub(r"[^\x00-\x7F]+", "", text)
    
    # 6. Remove punctuation (substitute with space to prevent joining words)
    text = re.sub(r"[^\w\s]", " ", text)
    
    # Remove extra spaces
    text = re.sub(r"\s+", " ", text).strip()
    
    return text

def preprocess_text(text):
    """
    Cleans, tokenizes, removes stopwords, lemmatizes the given text.
    Returns the processed tokens joined as a space-separated string.
    """
    cleaned = clean_text(text)
    
    # Tokenize
    tokens = nltk.word_tokenize(cleaned)
    
    # Remove stopwords and lemmatize
    processed_tokens = []
    for token in tokens:
        if token not in stop_words:
            # Lemmatize as noun (default) and verb
            lemmed = lemmatizer.lemmatize(token, pos='v')
            lemmed = lemmatizer.lemmatize(lemmed, pos='n')
            processed_tokens.append(lemmed)
            
    return " ".join(processed_tokens)

if __name__ == "__main__":
    test_text = "I love this! 😊 Check out http://google.com @someone #happy day. Running and eats."
    print("Original:", test_text)
    print("Cleaned: ", clean_text(test_text))
    print("Preprocessed:", preprocess_text(test_text))
