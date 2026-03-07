# nlp_engine.py
import re
import string
import warnings
from typing import Tuple, Dict, List, Optional
from pathlib import Path

import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer

from textblob import TextBlob
import pandas as pd
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import db
import config

# ────────────────────────────────────────────────
# Download required NLTK data (run once)
# ────────────────────────────────────────────────
try:
    nltk.data.find('tokenizers/punkt_tab')
    nltk.data.find('corpora/stopwords')
    nltk.data.find('corpora/wordnet')
except LookupError:
    nltk.download('punkt_tab', quiet=True)
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('wordnet', quiet=True)

# ────────────────────────────────────────────────
# Global objects
# ────────────────────────────────────────────────
_stop_words = set(stopwords.words('english'))
_lemmatizer = WordNetLemmatizer()

# ML model & vectorizer (loaded once)
BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / "models"

VECTORIZER_PATH = MODELS_DIR / "tfidf_vectorizer.pkl"
CLASSIFIER_PATH = MODELS_DIR / "issue_category_classifier.pkl"

clf_model = None
tfidf_vectorizer = None

if VECTORIZER_PATH.exists() and CLASSIFIER_PATH.exists():
    try:
        tfidf_vectorizer = joblib.load(VECTORIZER_PATH)
        clf_model = joblib.load(CLASSIFIER_PATH)
        print("SUCCESS: Trained ML classifier & vectorizer loaded successfully")
    except Exception as e:
        warnings.warn(f"Failed to load ML model: {e}\nFalling back to keyword-based classification.")
else:
    print("WARNING: ML model files not found in 'models/' → using keyword-based classification.")

# For similarity matching (lazy loaded)
_vectorizer = None
_issue_vectors = None
_stored_issues = None

# ────────────────────────────────────────────────
# 1. Text Preprocessing
# ────────────────────────────────────────────────
def preprocess_text(text: str) -> str:
    if not text or not isinstance(text, str):
        return ""
    
    text = text.lower()
    text = re.sub(r'http\S+|www\S+|@\S+|#\S+', '', text)
    text = text.translate(str.maketrans('', '', string.punctuation))
    
    tokens = word_tokenize(text)
    tokens = [
        _lemmatizer.lemmatize(word)
        for word in tokens
        if word not in _stop_words and len(word) > 2
    ]
    
    return ' '.join(tokens)

# ────────────────────────────────────────────────
# 2. Category & Department Classification (ML + fallback)
# ────────────────────────────────────────────────
def classify_issue(text: str) -> Tuple[str, str]:
    """
    Returns (category, department)
    Prefers trained ML model if available, otherwise falls back to keyword matching.
    """
    if clf_model is not None and tfidf_vectorizer is not None:
        try:
            text_vec = tfidf_vectorizer.transform([text])
            predicted = clf_model.predict(text_vec)[0]
            # Use same prediction for category and department
            return predicted, predicted
        except Exception as e:
            print(f"ML classification failed: {e} → falling back to keywords")

    # Fallback: keyword-based
    processed = preprocess_text(text)
    words = set(processed.split())
    
    best_dept = config.DEFAULT_DEPARTMENT
    best_score = 0
    
    for dept, keywords in config.DEPARTMENT_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in words)
        if score > best_score:
            best_score = score
            best_dept = dept
    
    category = best_dept if best_dept != config.DEFAULT_DEPARTMENT else "General Complaint"
    return category, best_dept


# ────────────────────────────────────────────────
# 3. Urgency Detection 
# ────────────────────────────────────────────────
def detect_urgency(text: str) -> str:
    """
    Returns: 'High', 'Medium', 'Low'
    Now supports time-based urgency detection (days/hours)
    """
    text_lower = text.lower()

    # 🔹 Step 1: Extract number of days
    days = 0
    day_matches = re.findall(r'(\d+)\s*day', text_lower)
    if day_matches:
        days = max([int(d) for d in day_matches])

    # 🔹 Step 2: Extract number of hours
    hours = 0
    hour_matches = re.findall(r'(\d+)\s*hour', text_lower)
    if hour_matches:
        hours = max([int(h) for h in hour_matches])

    # 🔹 Step 3: Time-based rules (YOUR REQUIREMENT)

    # 🚨 Rule 1: >= 2 days → HIGH
    if days >= 2:
        return "High"

    # 🚨 Rule 2: Health + >=1 day → HIGH
    # (only applies if you already classify health)
    try:
        _, department = classify_issue(text)
        if department == "Health" and days >= 1:
            return "High"
    except:
        pass

    # 🚨 Rule 3: >= 12 hours → MEDIUM
    if hours >= 12:
        return "Medium"

    # 🚨 Rule 4: Text patterns (important real-world phrases)
    if any(phrase in text_lower for phrase in [
        "since last week",
        "for many days",
        "long time",
        "past few days"
    ]):
        return "High"

    # 🔹 Step 4: fallback to your existing keyword logic
    high_count = sum(1 for kw in config.URGENCY_KEYWORDS["high"] if kw in text_lower)
    medium_count = sum(1 for kw in config.URGENCY_KEYWORDS["medium"] if kw in text_lower)

    if high_count >= 1:
        return "High"
    elif medium_count >= 2 or high_count + medium_count >= 2:
        return "Medium"
    else:
        return "Low"


# ────────────────────────────────────────────────
# 4. Emotion / Sentiment Score
# ────────────────────────────────────────────────
def detect_emotion(text: str) -> float:
    """
    Returns polarity score between -1.0 (very negative) and +1.0 (very positive)
    """
    if not text.strip():
        return 0.0
    
    blob = TextBlob(text)
    return round(blob.sentiment.polarity, 3)


# ────────────────────────────────────────────────
# 5. Load / Prepare Similar Issues Matching (TF-IDF)
# ────────────────────────────────────────────────
def load_issues_for_similarity():
    global _vectorizer, _issue_vectors, _stored_issues
    
    # Fetch last 500–1000 issues (adjust limit as needed)
    query = """
    SELECT issue_id, issue_text
    FROM issues
    ORDER BY created_at DESC
    LIMIT 800
    """
    rows = db.execute_query(query, fetch=True)
    
    if not rows:
        print("No issues found for similarity matching")
        return
    
    _stored_issues = rows
    texts = [row['issue_text'] for row in rows]
    
    _vectorizer = TfidfVectorizer(
        max_features=5000,
        stop_words='english',
        ngram_range=(1, 2)
    )
    
    _issue_vectors = _vectorizer.fit_transform(texts)
    print(f"Similarity index ready with {len(rows)} issues")


def find_similar_issues(text: str, top_n: int = 3) -> List[Dict]:
    """
    Returns list of similar past issues: [{'issue_id':, 'text':, 'similarity':}]
    """
    global _vectorizer, _issue_vectors, _stored_issues
    
    if _vectorizer is None or _issue_vectors is None:
        load_issues_for_similarity()
        if _vectorizer is None:
            return []
    
    processed = preprocess_text(text)
    if not processed.strip():
        return []
    
    query_vec = _vectorizer.transform([processed])
    similarities = cosine_similarity(query_vec, _issue_vectors).flatten()
    
    top_indices = similarities.argsort()[-top_n:][::-1]
    
    results = []
    for idx in top_indices:
        sim_score = similarities[idx]
        if sim_score < config.SIMILARITY_THRESHOLD:
            continue
        issue = _stored_issues[idx]
        results.append({
            'issue_id': issue['issue_id'],
            'text': issue['issue_text'][:180] + "..." if len(issue['issue_text']) > 180 else issue['issue_text'],
            'similarity': round(float(sim_score), 3)
        })
    
    return results


# ────────────────────────────────────────────────
# Main pipeline – called when citizen submits issue
# ────────────────────────────────────────────────
def process_new_issue(issue_text: str) -> Dict:
    """
    Full NLP pipeline for a new complaint
    Returns dict ready to insert into DB
    """
    if not issue_text.strip():
        raise ValueError("Issue text cannot be empty")
    
    category, department = classify_issue(issue_text)
    urgency = detect_urgency(issue_text)
    emotion_score = detect_emotion(issue_text)
    
    return {
        'issue_text': issue_text,
        'category': category,
        'urgency': urgency,
        'emotion_score': emotion_score,
        'department': department,
        'status': config.DEFAULT_ISSUE_STATUS
    }


# For testing / debugging
if __name__ == "__main__":
    sample = "There is no water supply since 3 days and my family is suffering badly, urgent help needed!"
    print("Sample:", sample)
    print("Processed:", preprocess_text(sample))
    print("Category/Dept:", classify_issue(sample))
    print("Urgency:", detect_urgency(sample))
    print("Emotion:", detect_emotion(sample))