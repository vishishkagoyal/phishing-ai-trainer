import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import joblib

print("1. Loading data...")
df = pd.read_csv('phishing_email.csv') 
df = df[['text', 'label']].dropna()

# Clean up the literal \n characters
df['text'] = df['text'].str.replace('\\n', ' ', regex=False)

print("2. Training model...")
X_train, X_test, y_train, y_test = train_test_split(df['text'], df['label'], test_size=0.2, random_state=42)

pipeline = Pipeline([
    ('tfidf', TfidfVectorizer(stop_words='english', max_features=5000)),
    ('clf', LogisticRegression(max_iter=1000))
])

pipeline.fit(X_train, y_train)
print(f"3. Accuracy: {pipeline.score(X_test, y_test):.2f}")

joblib.dump(pipeline, 'phishing_model.joblib')
print("4. Model saved as 'phishing_model.joblib'")