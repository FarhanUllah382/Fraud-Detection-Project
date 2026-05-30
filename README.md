# 🛡️ SpamShield AI
### Advanced AI-Powered Spam, Scam & Phishing Detection System

> A portfolio-quality application demonstrating Machine Learning, NLP, Software Engineering,  
> Database Management, REST API development, Analytics, and Deployment skills.

---

## 📸 Features at a Glance

| Feature | Details |
|---|---|
| **NLP Pipeline** | TF-IDF + Lowercasing, Stopword removal, Lemmatization |
| **3 ML Models** | Naive Bayes · Logistic Regression · SVM (best auto-selected) |
| **Explainability** | Top contributing keywords per prediction |
| **Confidence Scores** | Spam % and Ham % for every prediction |
| **Scam Analysis** | URL/phone/email detection + risk score 0–100 |
| **Modern GUI** | Dark/Light mode · History · Analytics · Batch analysis |
| **REST API** | `/predict` `/history` `/statistics` `/export` `/metrics` |
| **Database** | SQLite — every prediction persisted with full metadata |
| **Model Persistence** | Joblib save/load — no retraining on every startup |
| **Docker Ready** | Single `docker-compose up` deployment |

---

## 🗂️ Project Structure

```
SpamDetector/
├── main.py                    # Entry point
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
│
├── app/
│   ├── core/
│   │   ├── preprocessor.py    # NLP pipeline (TF-IDF, lemmatization…)
│   │   └── model_manager.py   # Train / predict / explain / persist
│   │
│   ├── api/
│   │   └── routes.py          # Flask REST API
│   │
│   ├── gui/
│   │   └── main_window.py     # Tkinter GUI (dark mode, history, charts)
│   │
│   └── database/
│       └── db.py              # SQLite layer
│
├── models/                    # Saved .joblib model files (auto-created)
├── data/
│   ├── spam.csv               # ← Place your dataset here
│   └── predictions.db         # Auto-created SQLite database
└── logs/
    └── spamshield.log         # Auto-created log file
```

---

## ⚙️ Installation

### 1. Clone / download this project

```bash
git clone https://github.com/yourname/SpamShield-AI.git
cd SpamShield-AI
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Download the dataset

Download the **SMS Spam Collection** dataset from Kaggle:  
🔗 https://www.kaggle.com/datasets/uciml/sms-spam-collection-dataset

Place the file as: `data/spam.csv`

---

## 🚀 Running the Application

### GUI mode (default)
```bash
python main.py
```

### GUI + REST API
```bash
python main.py --api
```

### API only (headless / server)
```bash
python main.py --no-gui --api --port 5000
```

### Force retrain
```bash
python main.py --retrain
```

---

## 🐳 Docker Deployment

```bash
# Build and run (API-only, port 5000)
docker-compose up --build

# Or manually
docker build -t spamshield .
docker run -p 5000:5000 -v $(pwd)/data:/app/data spamshield
```

---

## 🔌 REST API Reference

Base URL: `http://localhost:5000`

### POST `/predict`
Analyze a message.

**Request:**
```json
{ "message": "Congratulations! You've won a £1000 prize. Click here to claim now!" }
```

**Response:**
```json
{
  "prediction": "spam",
  "confidence": { "spam": 97.3, "ham": 2.7 },
  "scam_analysis": {
    "risk_score": 82,
    "found_phrases": ["congratulations", "click here", "claim"],
    "urls": 1,
    "short_urls": 0,
    "phones": 0,
    "emails": 0
  },
  "top_words": [
    { "word": "congratulations", "score": 0.421 },
    { "word": "won", "score": 0.387 }
  ],
  "model_used": "SVM"
}
```

### GET `/history`
```
GET /history?limit=50&offset=0&search=win
```

### GET `/statistics`
Returns total counts, spam rate, daily and weekly breakdown.

### GET `/metrics`
Returns accuracy, precision, recall, F1 for all three models.

### GET `/export`
Downloads full prediction history as CSV.

---

## 🏆 Model Performance (typical results on SMS Spam Collection)

| Model | Accuracy | Precision | Recall | F1-Score |
|---|---|---|---|---|
| Naive Bayes | ~97.5% | ~96.8% | ~94.2% | ~95.5% |
| Logistic Regression | ~98.4% | ~97.9% | ~96.1% | ~97.0% |
| **SVM** | **~98.7%** | **~98.3%** | **~96.8%** | **~97.5%** |

*SVM is typically auto-selected as the best model.*

---

## 📦 Tech Stack

- **Python 3.10+**
- **scikit-learn** — ML models, TF-IDF
- **NLTK** — NLP preprocessing
- **Tkinter** — GUI
- **Flask** — REST API
- **SQLite** — Database
- **Joblib** — Model persistence
- **Docker** — Containerisation

---

## 📄 License

MIT License — free to use for educational and portfolio purposes.

---

*Built as an internship portfolio project demonstrating full-stack ML engineering.*
