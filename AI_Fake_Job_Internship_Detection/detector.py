import os, re, joblib

MODEL_PATH = os.path.join("model", "fake_job_model.joblib")
PIPELINE = joblib.load(MODEL_PATH) if os.path.exists(MODEL_PATH) else None

WARNING_PATTERNS = {
    "Upfront payment request": r"\b(registration fee|processing fee|pay.*(fee|amount)|security deposit|training fee)\b",
    "Guaranteed selection": r"\b(guaranteed (job|internship|selection)|100% selection|no interview required)\b",
    "Unusually urgent pressure": r"\b(immediate joining|limited seats|apply immediately|within \d+ hours)\b",
    "Sensitive information request": r"\b(share.*(otp|bank password|pin)|bank details|card details)\b",
    "Unverified communication": r"\b(whatsapp only|telegram only|personal gmail)\b"
}

def analyze_text(raw):
    clean = re.sub(r"\s+", " ", raw).strip()
    findings = [label for label, pattern in WARNING_PATTERNS.items() if re.search(pattern, clean, re.I)]
    if PIPELINE is not None:
        prediction = int(PIPELINE.predict([clean])[0])
        probability = PIPELINE.predict_proba([clean])[0]
        fake_index = list(PIPELINE.classes_).index(1) if 1 in PIPELINE.classes_ else 0
        score = round(float(probability[fake_index]) * 100)
        model_note = "Trained ML model"
    else:
        # Transparent demo fallback; train_model.py can create the ML pipeline.
        score = min(95, len(findings) * 22 + (10 if len(clean) < 180 else 0))
        model_note = "Rule-based demo (train the ML model for ML predictions)"
        prediction = int(score >= 45)
    verdict = "High Risk" if score >= 70 else "Needs Verification" if score >= 35 else "Lower Risk"
    if not findings:
        findings = ["No listed warning phrase was detected; this does not prove the offer is genuine."]
    recommendations = [
        "Verify the employer using its official website and independently found contact details.",
        "Do not pay money to secure a job or internship.",
        "Check the sender's email domain, company address and written terms.",
        "Never share OTPs, passwords or banking PINs."
    ]
    return {"score": score, "verdict": verdict, "findings": findings,
            "recommendations": recommendations, "model_note": model_note,
            "prediction": "Potentially fraudulent" if prediction else "No strong fraud signal"}
