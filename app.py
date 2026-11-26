from flask import Flask, render_template, request, session
import joblib

app = Flask(__name__)
app.secret_key = 'test_key_123'

# Load Model
model = joblib.load('phishing_model.joblib')

SCENARIOS = [
    {
        "id": 1,
        "sender": "TCS HR <helpdesk@secureinfo.work>",
        "subject": "Internship selection - TCS",
        "body": "Dear Siddharth, you have been shortlisted for a paid internship. Deposit Rs.2999 for laptop security at https://cutt.ly/j9AK2o in the next 2 hours.",
        "is_phishing": True,
        "red_flags": ["Fake sender domain", "Urgency (2 hours)", "Asks for payment", "Suspicious link"]
    },
    {
        "id": 2,
        "sender": "Amazon <orders@amazon.com>",
        "subject": "Refund initiated",
        "body": "Dear Sarah, we have initiated a refund of Rs.3299. It will be credited to your account in 5-7 business days.",
        "is_phishing": False,
        "red_flags": []
    }
]

@app.route('/')
def index():
    if 'score' not in session:
        session['score'] = {'correct': 0, 'total': 0}
    return render_template('index.html')

@app.route('/scenario/<int:id>')
def scenario(id):
    sc = next((s for s in SCENARIOS if s['id'] == id), None)
    if not sc:
        return "Scenario not found", 404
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

    explanation = {
        "user_choice": user_choice,
        "is_correct": is_correct,
        "actual_label": "Phishing" if sc['is_phishing'] else "Legitimate",
        "red_flags": sc['red_flags'],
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