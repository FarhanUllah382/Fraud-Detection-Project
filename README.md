<div align="center">

<img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
<img src="https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white"/>
<img src="https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white"/>
<img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white"/>
<img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white"/>
<img src="https://img.shields.io/badge/NLTK-154f3c?style=for-the-badge&logo=python&logoColor=white"/>

# 🛡️ SpamShield AI
### Advanced AI-Powered Spam, Scam & Phishing Detection System

> A portfolio-quality desktop application that detects spam, scams, and phishing attempts  
> using Machine Learning, NLP, REST API, database persistence, and a modern GUI —  
> built to demonstrate full-stack AI engineering skills for internship applications.

</div>

---

## 📸 Screenshots

### 🔍 Spam Detection — Live Analysis
> Analyzed a fake prize scam message — **99.6% spam confidence** with suspicious signals detected in real time.

![Spam Detection](docs/screenshots/detect.png)

### 📊 Analytics Dashboard
> Tracks every analyzed message with daily activity charts, spam rate, and total counts.

![Analytics Dashboard](docs/screenshots/analytics.png)

---

## ✨ Key Features

| Category | What It Does |
|---|---|
| 🧠 **NLP Pipeline** | TF-IDF Vectorizer · Lowercasing · Stopword removal · Lemmatization |
| 🤖 **3 ML Models** | Naive Bayes · Logistic Regression · SVM — best model auto-selected |
| 📊 **Confidence Scores** | Shows Spam % and Ham % for every single prediction |
| 🔎 **Explainability** | Highlights the exact keywords that triggered the spam verdict |
| 🚨 **Scam Analysis** | Detects URLs, shortened links, phone numbers, emails, scam phrases |
| ⚠️ **Risk Score** | Generates a 0–100 risk score based on message content patterns |
| 🎨 **Modern GUI** | Dark / Light mode · History panel · Analytics · Batch file analysis |
| 🌐 **REST API** | Full Flask API with `/predict` `/history` `/statistics` `/export` |
| 🗄️ **Database** | Every prediction saved to SQLite with timestamp + full metadata |
| 💾 **Model Persistence** | Models saved with Joblib — no retraining on every startup |
| 🐳 **Docker Ready** | Single `docker-compose up` deploys the full application |

---

## 🗂️ Project Structure

```
SpamDetector/
├── main.py                        # Entry point — boots everything
├── requirements.txt               # All Python dependencies
├── Dockerfile                     # Container build config
├── docker-compose.yml             # One-command deployment
│
├── app/
│   ├── core/
│   │   ├── preprocessor.py        # NLP pipeline (TF-IDF, NLTK, lemmatization)
│   │   └── model_manager.py       # Train · predict · explain · persist
│   │
│   ├── api/
│   │   └── routes.py              # Flask REST API (5 endpoints)
│   │
│   ├── gui/
│   │   └── main_window.py         # Full Tkinter GUI (dark mode, charts, history)
│   │
│   └── database/
│       └── db.py                  # SQLite — save, query, export predictions
│
├── models/                        # Saved .joblib model files (auto-created)
├── data/
│   ├── spam.csv                   # ← Place your dataset here
│   └── predictions.db             # Auto-created SQLite database
├── docs/
│   └── screenshots/               # README screenshots
└── logs/
    └── spamshield.log             # Auto-created application log
```

---

## ⚙️ Installation & Setup

### 1️⃣ Clone the repository

```bash
git clone https://github.com/yourname/SpamShield-AI.git
cd SpamShield-AI
```

### 2️⃣ Create a virtual environment

```bash
python -m venv venv

# Windows CMD
venv\Scripts\activate

# Windows PowerShell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
venv\Scripts\Activate.ps1

# macOS / Linux
source venv/bin/activate
```

### 3️⃣ Install dependencies

```bash
pip install -r requirements.txt
```

### 4️⃣ Download the dataset

Download the **SMS Spam Collection** dataset from Kaggle:  
🔗 https://www.kaggle.com/datasets/uciml/sms-spam-collection-dataset

Place it at: `data/spam.csv`

---

## 🚀 Running the Application

```bash
# Launch GUI (default)
python main.py

# Launch GUI + REST API on port 5000
python main.py --api

# API only — no GUI (for servers / Docker)
python main.py --no-gui --api --port 5000

# Force retrain all models from scratch
python main.py --retrain
```

> **First run** takes ~60 seconds to train all 3 models. Every run after that loads instantly from saved files.

---

## 🐳 Docker Deployment

```bash
# Build and start (API on port 5000)
docker-compose up --build

# Or run manually
docker build -t spamshield .
docker run -p 5000:5000 -v $(pwd)/data:/app/data spamshield
```

---

## 🔌 REST API Reference

Base URL: `http://localhost:5000`

### `POST /predict` — Analyze a message

**Request:**
```json
{
  "message": "CONGRATULATIONS! You have won $10,000. Claim your prize at http://claim-prize-now.com"
}
```

**Response:**
```json
{
  "prediction": "spam",
  "confidence": {
    "spam": 99.6,
    "ham": 0.4
  },
  "scam_analysis": {
    "risk_score": 82,
    "found_phrases": ["you have won", "claim your prize"],
    "urls": 1,
    "short_urls": 0,
    "phones": 0,
    "emails": 0
  },
  "top_words": [
    { "word": "congratulations", "score": 0.421 },
    { "word": "won", "score": 0.387 },
    { "word": "prize", "score": 0.341 }
  ],
  "model_used": "SVM"
}
```

### `GET /history` — Fetch prediction history
```
GET /history?limit=50&offset=0&search=prize
```

### `GET /statistics` — Dashboard data
Returns total counts, spam rate, and daily/weekly breakdown.

### `GET /metrics` — Model comparison
Returns accuracy, precision, recall, F1 for all three models.

### `GET /export` — Download CSV
Downloads full prediction history as a `.csv` file.

---

## 🏆 Model Performance

Tested on the SMS Spam Collection dataset (5,572 messages):

| Model | Accuracy | Precision | Recall | F1-Score |
|---|:---:|:---:|:---:|:---:|
| Naive Bayes | ~97.5% | ~96.8% | ~94.2% | ~95.5% |
| Logistic Regression | ~98.4% | ~97.9% | ~96.1% | ~97.0% |
| ⭐ **SVM (Best)** | **~98.7%** | **~98.3%** | **~96.8%** | **~97.5%** |

The best model is **automatically selected** at runtime based on F1-score.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Machine Learning | scikit-learn (NB, LR, SVM) |
| NLP | NLTK, TF-IDF Vectorizer |
| GUI | Tkinter |
| REST API | Flask |
| Database | SQLite |
| Model Persistence | Joblib |
| Containerisation | Docker, docker-compose |

---

## 📄 License

MIT License — free to use for educational and portfolio purposes.

---

<div align="center">

*Built as a portfolio project to demonstrate Machine Learning, NLP, Software Engineering,*  
*Database Management, API Development, and Deployment skills — for internship applications.*

⭐ **Star this repo if you found it useful!**

</div>

