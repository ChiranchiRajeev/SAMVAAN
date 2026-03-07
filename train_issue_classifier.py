# train_issue_classifier.py
import pandas as pd
import joblib
import os
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score
from sklearn.pipeline import Pipeline

# ────────────────────────────────────────────────
# Paths (Windows-friendly with raw string)
# ────────────────────────────────────────────────
DATA_FILE = r"C:\Users\pc\OneDrive\Documents\SAMVAAN\data\training_data.csv"
MODELS_DIR = "models"

os.makedirs(MODELS_DIR, exist_ok=True)

VECTORIZER_PATH = os.path.join(MODELS_DIR, "tfidf_vectorizer.pkl")
CLASSIFIER_PATH = os.path.join(MODELS_DIR, "issue_category_classifier.pkl")

# ────────────────────────────────────────────────
# Load data
# ────────────────────────────────────────────────
print("Loading training data...")
try:
    df = pd.read_csv(DATA_FILE)
except FileNotFoundError:
    print(f"Error: File not found → {DATA_FILE}")
    print("Make sure you ran generate_training_data.py first.")
    exit(1)

print(f"Dataset shape: {df.shape}")
print("\nCategory distribution:")
print(df['true_category'].value_counts(normalize=True).round(4) * 100, "%")

X = df['issue_text']
y = df['true_category']  # target label

# ────────────────────────────────────────────────
# Split (80% train, 20% test)
# ────────────────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

print(f"\nTraining samples: {len(X_train):,} | Test samples: {len(X_test):,}")

# ────────────────────────────────────────────────
# Build pipeline: TF-IDF + Logistic Regression
# ────────────────────────────────────────────────
# multi_class parameter is REMOVED (not needed in scikit-learn ≥ 1.5)
pipeline = Pipeline([
    ('tfidf', TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        stop_words='english',
        min_df=2,
        max_df=0.95
    )),
    ('clf', LogisticRegression(
        solver='lbfgs',
        max_iter=500,
        random_state=42,
        class_weight='balanced'   # helps with slight class imbalance
    ))
])

# Alternative (if you prefer Naive Bayes):
# ('clf', MultinomialNB())

# ────────────────────────────────────────────────
# Train
# ────────────────────────────────────────────────
print("\nTraining model... (this may take a few seconds)")
pipeline.fit(X_train, y_train)

# ────────────────────────────────────────────────
# Evaluate
# ────────────────────────────────────────────────
y_pred = pipeline.predict(X_test)

acc = accuracy_score(y_test, y_pred)
print(f"\nModel Performance on Test Set:")
print(f"Accuracy: {acc:.4f}  ({acc*100:.2f}%)")

print("\nDetailed Classification Report:")
print(classification_report(y_test, y_pred, digits=3))

# ────────────────────────────────────────────────
# Save model components – with debug prints
# ────────────────────────────────────────────────
print("\n=== Saving Debug Info ===")
print("Current working directory:", os.getcwd())

full_vectorizer_path = os.path.abspath(VECTORIZER_PATH)
full_classifier_path = os.path.abspath(CLASSIFIER_PATH)

print("Trying to save vectorizer to:", full_vectorizer_path)
print("Trying to save classifier to:", full_classifier_path)

try:
    joblib.dump(pipeline.named_steps['tfidf'], full_vectorizer_path)
    print("Vectorizer SAVED successfully")
    
    joblib.dump(pipeline.named_steps['clf'], full_classifier_path)
    print("Classifier SAVED successfully")
    
    print("\nCheck these exact locations in File Explorer:")
    print("Vectorizer:", full_vectorizer_path)
    print("Classifier:", full_classifier_path)
except Exception as e:
    print("SAVE FAILED with error:", str(e))
    print("Common fixes: run as admin, move project out of OneDrive, check disk space")