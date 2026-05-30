"""
Advanced ML Model Manager
Trains Naive Bayes, Logistic Regression, and SVM.
Saves/loads models with Joblib for persistence.
"""

import os
import logging
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Tuple, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score,
    recall_score, f1_score, classification_report
)
from sklearn.calibration import CalibratedClassifierCV

from app.core.preprocessor import preprocessor

logger = logging.getLogger(__name__)

MODELS_DIR = Path("models")
MODELS_DIR.mkdir(exist_ok=True)

MODEL_PATH = MODELS_DIR / "best_model.joblib"
VECTORIZER_PATH = MODELS_DIR / "tfidf_vectorizer.joblib"
METRICS_PATH = MODELS_DIR / "model_metrics.joblib"


class ModelManager:
    """Manages training, evaluation, persistence, and prediction."""

    def __init__(self):
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.best_model = None
        self.best_model_name: str = ""
        self.all_metrics: Dict = {}
        self.feature_names: list = []
        self.is_loaded: bool = False

    # ------------------------------------------------------------------ #
    #  Training
    # ------------------------------------------------------------------ #

    def train(self, data_path: str = "data/spam.csv") -> Dict:
        """Full training pipeline. Returns metrics for all models."""
        logger.info("Starting training pipeline …")

        # ---- Load & clean data ----------------------------------------
        df = self._load_data(data_path)
        df['clean_text'] = df['text'].apply(preprocessor.clean_text)

        X = df['clean_text']
        y = df['label']  # 0 = spam, 1 = ham

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        # ---- TF-IDF vectorizer ----------------------------------------
        self.vectorizer = TfidfVectorizer(
            max_features=10_000,
            ngram_range=(1, 2),
            sublinear_tf=True,
            min_df=2,
        )
        X_train_vec = self.vectorizer.fit_transform(X_train)
        X_test_vec  = self.vectorizer.transform(X_test)
        self.feature_names = self.vectorizer.get_feature_names_out().tolist()

        # ---- Define models --------------------------------------------
        models = {
            "Naive Bayes": MultinomialNB(alpha=0.1),
            "Logistic Regression": LogisticRegression(
                max_iter=1000, C=1.0, random_state=42
            ),
            "SVM": CalibratedClassifierCV(
                LinearSVC(max_iter=2000, C=1.0, random_state=42)
            ),
        }

        # ---- Train & evaluate each ------------------------------------
        best_f1 = -1.0
        results = {}

        for name, clf in models.items():
            try:
                clf.fit(X_train_vec, y_train)
                y_pred = clf.predict(X_test_vec)

                metrics = {
                    "accuracy":  round(accuracy_score(y_test, y_pred) * 100, 2),
                    "precision": round(precision_score(y_test, y_pred, zero_division=0) * 100, 2),
                    "recall":    round(recall_score(y_test, y_pred, zero_division=0) * 100, 2),
                    "f1":        round(f1_score(y_test, y_pred, zero_division=0) * 100, 2),
                    "report":    classification_report(y_test, y_pred,
                                                       target_names=["Spam", "Ham"]),
                }
                results[name] = metrics
                logger.info(f"{name}: F1={metrics['f1']}%  Acc={metrics['accuracy']}%")

                if metrics["f1"] > best_f1:
                    best_f1 = metrics["f1"]
                    self.best_model = clf
                    self.best_model_name = name

            except Exception as e:
                logger.error(f"Training {name} failed: {e}")

        self.all_metrics = results
        self._save()
        self.is_loaded = True
        logger.info(f"Best model: {self.best_model_name} (F1={best_f1}%)")
        return results

    # ------------------------------------------------------------------ #
    #  Prediction
    # ------------------------------------------------------------------ #

    def predict(self, text: str) -> Dict:
        """Predict a single message. Returns full result dict."""
        if not self.is_loaded:
            raise RuntimeError("Model not loaded. Call train() or load() first.")

        clean = preprocessor.clean_text(text)
        vec   = self.vectorizer.transform([clean])

        label     = self.best_model.predict(vec)[0]          # 0=spam, 1=ham
        proba     = self.best_model.predict_proba(vec)[0]    # [p_spam, p_ham]

        spam_conf = round(float(proba[0]) * 100, 1)
        ham_conf  = round(float(proba[1]) * 100, 1)

        top_words = self._top_contributing_words(vec, label)
        scam_info = self._scam_analysis(text)

        return {
            "label":       "spam" if label == 0 else "ham",
            "spam_conf":   spam_conf,
            "ham_conf":    ham_conf,
            "top_words":   top_words,
            "scam":        scam_info,
            "clean_text":  clean,
            "model_used":  self.best_model_name,
        }

    # ------------------------------------------------------------------ #
    #  Explainability
    # ------------------------------------------------------------------ #

    def _top_contributing_words(self, vec, label, top_n: int = 10) -> list:
        """Return words that pushed the prediction most."""
        try:
            log_prob = self.best_model.predict_log_proba(vec)
            feature_arr = vec.toarray()[0]
            scores = feature_arr * (log_prob[0][0] - log_prob[0][1])  # spam vs ham
            top_idx = np.argsort(np.abs(scores))[::-1][:top_n]
            words = []
            for i in top_idx:
                if i < len(self.feature_names) and feature_arr[i] > 0:
                    words.append({
                        "word":  self.feature_names[i],
                        "score": round(float(scores[i]), 4),
                    })
            return words
        except Exception:
            return []

    # ------------------------------------------------------------------ #
    #  Scam / risk analysis
    # ------------------------------------------------------------------ #

    SCAM_PHRASES = [
        "you have won", "click here", "free prize", "urgent action",
        "verify your account", "bank account", "limited time offer",
        "claim your reward", "congratulations you", "password expired",
        "suspended account", "wire transfer", "western union",
        "nigerian prince", "lottery winner", "dear beneficiary",
        "final notice", "act now", "risk free", "100% free",
        "make money fast", "work from home", "earn extra cash",
        "no credit check", "pre-approved", "dear customer",
    ]

    def _scam_analysis(self, text: str) -> Dict:
        """Pattern-based scam/phishing risk analysis."""
        import re
        lower = text.lower()
        feats = preprocessor.extract_features(text)
        found_phrases = [p for p in self.SCAM_PHRASES if p in lower]

        risk = 0
        risk += min(feats["url_count"] * 10, 20)
        risk += min(feats["short_url_count"] * 15, 30)
        risk += min(feats["phone_count"] * 8, 16)
        risk += min(feats["email_count"] * 8, 16)
        risk += min(len(found_phrases) * 7, 35)
        risk += min(feats["exclamation_count"] * 3, 9)
        risk += min(feats["currency_symbols"] * 5, 15)
        risk += min(int(feats["caps_ratio"] * 40), 20)
        risk = min(risk, 100)

        return {
            "risk_score":     risk,
            "found_phrases":  found_phrases,
            "urls":           feats["url_count"],
            "short_urls":     feats["short_url_count"],
            "phones":         feats["phone_count"],
            "emails":         feats["email_count"],
        }

    # ------------------------------------------------------------------ #
    #  Persistence
    # ------------------------------------------------------------------ #

    def _save(self):
        joblib.dump(self.vectorizer, VECTORIZER_PATH)
        joblib.dump(self.best_model,  MODEL_PATH)
        joblib.dump({
            "metrics":    self.all_metrics,
            "model_name": self.best_model_name,
            "features":   self.feature_names,
        }, METRICS_PATH)
        logger.info("Models saved to disk.")

    def load(self) -> bool:
        """Load pre-trained models from disk. Returns True on success."""
        try:
            self.vectorizer      = joblib.load(VECTORIZER_PATH)
            self.best_model      = joblib.load(MODEL_PATH)
            meta                 = joblib.load(METRICS_PATH)
            self.all_metrics     = meta["metrics"]
            self.best_model_name = meta["model_name"]
            self.feature_names   = meta["features"]
            self.is_loaded       = True
            logger.info(f"Loaded model '{self.best_model_name}' from disk.")
            return True
        except FileNotFoundError:
            logger.info("No saved model found. Training required.")
            return False
        except Exception as e:
            logger.error(f"Model load error: {e}")
            return False

    # ------------------------------------------------------------------ #
    #  Data loading helper
    # ------------------------------------------------------------------ #

    @staticmethod
    def _load_data(path: str) -> pd.DataFrame:
        encodings = ['latin-1', 'utf-8', 'cp1252']
        for enc in encodings:
            try:
                df = pd.read_csv(path, encoding=enc)
                break
            except Exception:
                continue
        else:
            raise FileNotFoundError(f"Cannot read dataset at {path}")

        # Normalise column names
        col_map = {}
        for col in df.columns:
            lo = col.strip().lower()
            if lo in ('v1', 'label', 'category', 'class', 'type'):
                col_map[col] = 'label_raw'
            elif lo in ('v2', 'message', 'text', 'sms', 'email'):
                col_map[col] = 'text'
        df.rename(columns=col_map, inplace=True)

        df = df[['label_raw', 'text']].dropna()
        df['label'] = df['label_raw'].str.strip().str.lower().map(
            {'ham': 1, 'spam': 0}
        )
        df.dropna(subset=['label'], inplace=True)
        df['label'] = df['label'].astype(int)
        logger.info(f"Dataset loaded: {len(df)} rows  "
                    f"(spam={( df['label']==0).sum()}, ham={(df['label']==1).sum()})")
        return df


# Singleton
model_manager = ModelManager()
