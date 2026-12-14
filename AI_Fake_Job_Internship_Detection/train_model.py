"""Train on EMSCAD CSV. Expected columns: description and fraudulent (0 genuine, 1 fake)."""
import sys, joblib, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report

csv_path = sys.argv[1] if len(sys.argv) > 1 else "dataset/fake_job_postings.csv"
df = pd.read_csv(csv_path)
required = {"description", "fraudulent"}
if not required.issubset(df.columns):
    raise ValueError(f"CSV must contain columns: {required}")
df = df.dropna(subset=["description", "fraudulent"])
X_train, X_test, y_train, y_test = train_test_split(
    df["description"].astype(str), df["fraudulent"].astype(int),
    test_size=0.2, random_state=42, stratify=df["fraudulent"].astype(int))
model = Pipeline([
    ("tfidf", TfidfVectorizer(stop_words="english", max_features=30000, ngram_range=(1,2))),
    ("classifier", LogisticRegression(class_weight="balanced", max_iter=1000))
])
model.fit(X_train, y_train)
print(classification_report(y_test, model.predict(X_test), digits=3))
joblib.dump(model, "model/fake_job_model.joblib")
print("Saved model/fake_job_model.joblib")
