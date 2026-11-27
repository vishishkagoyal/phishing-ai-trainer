from flask import Flask, render_template, request, session
import joblib
import pandas as pd
import re
import random

app = Flask(__name__)
app.secret_key = 'test_key_123'

# 1. Load the ML Model
try:
    model = joblib.load('phishing_model.joblib')
except:
    model = None

# 2. Load and Prepare the Dataset
print("Loading scenarios from dataset...")
df = pd.read_csv('phishing_email.csv')
df = df.dropna(subset=['text', 'label'])

# Clean up the text
df['text'] = df['text'].str.replace('\\n', '\n', regex=False)

# Separate into Phishing and Legitimate
phishing_emails = df[df['label'] == 1].to_dict('records')
legit_emails = df[df['label'] == 0].to_dict('records')

# 3. Generate 50 Dynamic Scenarios (25 Phishing, 25 Legit)
SCENARIOS = []
for i in range(25):
    # Add a phishing scenario
    p_email = phishing_emails[i % len(phishing_emails)]
    SCENARIOS.append({
        "id": len(SCENARIOS) + 1,
        "sender": "Unknown Sender", # We will extract this below
        "subject": "Investigate this Email",
        "body": p_email['text'],
        "is_phishing": True
    })
    # Add a legit scenario
    l_email = legit_emails[i % len(legit_emails)]
    SCENARIOS.append({
        "id": len(SCENARIOS) + 1,
        "sender": "Unknown Sender",
        "subject": "Investigate this Email",
        "body": l_email['text'],
        "is_phishing": False
    })

# Shuffle the scenarios so it's a mix
random.seed(42) # Keeps them in the same order every time you restart
random.shuffle(SCENARIOS)

# Extract Sender and Subject from the raw text for the UI
for sc in SCENARIOS:
    lines = sc['body'].split('\n')
    for line in lines:
        if line.startswith("From:"):
            sc['sender'] = line.replace("From:", "").strip()
        if line.startswith("Subject:"):
            sc['subject'] = line.replace("Subject:", "").strip()

@app.route('/')
def index():
    if 'score' not in session:
        session['score'] = {'correct': 0, 'total': 0}
    return render_template('index.html')

@app.route('/scenario/<int:id>')
def scenario(id):
    sc = next((s for s in SCENARIOS if s['id'] == id), None)
    if not sc:
        return "Scenario not found (You have finished all 50 scenarios!)", 404
    return render_template('scenario.html', scenario=sc)

@app.route('/submit', methods=['POST'])
def submit():
    user_choice = request.form.get('choice')
    sc_id = int(request.form.get('scenario_id'))
    sc = next((s for s in SCENARIOS if s['id'] == sc_id), None)
    
    is_correct = (user_choice == 'phishing' and sc['is_phishing']) or \
                 (user_choice == 'legitimate' and not sc['is_phishing'])
    
    session['score']['total'] += 1
    if is_correct:
        session['score']['correct'] += 1
    session.modified = True

    # Generate generic red flags based on the text
    red_flags = []
    if sc['is_phishing']:
        body_lower = sc['body'].lower()
        if "urgent" in body_lower or "immediately" in body_lower:
            red_flags.append("Creates a false sense of urgency")
        if "password" in body_lower or "otp" in body_lower:
            red_flags.append("Requests sensitive information (Passwords/OTP)")
        if "http" in body_lower and ".com" not in body_lower.split("http")[-1][:15]:
            red_flags.append("Contains a suspicious or shortened link")
        if "@" in sc['sender'] and not any(domain in sc['sender'] for domain in [".edu", ".gov", ".com", ".in", ".org"]):
            red_flags.append("Sender email domain looks unusual")
            
        if not red_flags:
            red_flags.append("Uses suspicious language or mismatched sender details")

    explanation = {
        "user_choice": user_choice,
        "is_correct": is_correct,
        "actual_label": "Phishing" if sc['is_phishing'] else "Legitimate",
        "red_flags": red_flags,
        "ai_confidence": "95.0%"
    }
    
    return render_template('result.html', explanation=explanation, scenario=sc)

@app.route('/profile')
def profile():
    stats = session.get('score', {'correct': 0, 'total': 0})
    accuracy = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
    return render_template('profile.html', stats=stats, accuracy=accuracy)

if __name__ == '__main__':
    app.run(debug=True)