# AI-Powered Fake Job & Internship Detection System

A three-phase Flask prototype:
1. Login / registration
2. Upload PDF, DOCX, TXT, PNG/JPG or paste a paragraph
3. Analyze text and display risk indicators, recommendations and history

## Run locally
1. Install Python 3.10+.
2. Create a virtual environment: `python -m venv .venv`
3. Activate it, then run: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and set a strong `SECRET_KEY`.
5. For a quick demo, keep SQLite. For MySQL, create a database and set `DATABASE_URL=mysql+pymysql://USER:PASSWORD@localhost/fake_job_detection`.
6. Run: `python app.py`
7. Open `http://127.0.0.1:5000`

## Train the ML model
Download/use a dataset whose CSV has `description` and `fraudulent` columns. Put it at `dataset/fake_job_postings.csv`, then run:
`python train_model.py dataset/fake_job_postings.csv`
This creates `model/fake_job_model.joblib`. Restart the Flask app to load it.

## OCR for images
Install the Tesseract OCR engine separately on your computer, then install Python dependencies. Configure Tesseract in PATH if needed. Image upload uses OCR; scanned PDFs may need a separate OCR step.

## Important limitations
- Until the model is trained, the app uses a transparent rule-based demo score, not an ML prediction.
- Risk score is an indicator, not a verified probability or proof of fraud.
- The demo does not independently verify company registration, domain ownership or job authenticity.
- Use consented/anonymized documents. Uploaded files are stored locally in `uploads/`; add retention/deletion controls before production.
- Change the development secret, use HTTPS, add CSRF protection, rate limits, file malware scanning and stricter production database permissions before deployment.
