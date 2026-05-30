"""
Advanced NLP Preprocessing Pipeline
Handles text cleaning, stopword removal, lemmatization
"""

import re
import string
import logging
from typing import List

logger = logging.getLogger(__name__)

try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.stem import WordNetLemmatizer
    from nltk.tokenize import word_tokenize

    # Download required NLTK data
    for pkg in ['stopwords', 'wordnet', 'punkt', 'punkt_tab', 'omw-1.4']:
        try:
            nltk.download(pkg, quiet=True)
        except Exception:
            pass

    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    logger.warning("NLTK not available. Using basic preprocessing.")


class TextPreprocessor:
    """Advanced text preprocessing for spam detection."""

    def __init__(self):
        if NLTK_AVAILABLE:
            self.lemmatizer = WordNetLemmatizer()
            self.stop_words = set(stopwords.words('english'))
            # Keep negation words — important for sentiment
            self.stop_words -= {'no', 'not', 'nor', 'neither', 'never', 'none'}
        else:
            self.lemmatizer = None
            self.stop_words = set()

    def clean_text(self, text: str) -> str:
        """Full preprocessing pipeline."""
        if not isinstance(text, str):
            text = str(text)

        # Lowercase
        text = text.lower()

        # Remove URLs
        text = re.sub(r'http\S+|www\S+|https\S+', ' url ', text, flags=re.MULTILINE)

        # Replace email addresses
        text = re.sub(r'\S+@\S+', ' email ', text)

        # Replace phone numbers
        text = re.sub(r'(\+?\d[\d\s\-().]{7,}\d)', ' phone ', text)

        # Remove HTML tags
        text = re.sub(r'<[^>]+>', ' ', text)

        # Remove punctuation (keep spaces)
        text = text.translate(str.maketrans(string.punctuation, ' ' * len(string.punctuation)))

        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        if NLTK_AVAILABLE:
            try:
                tokens = word_tokenize(text)
                tokens = [
                    self.lemmatizer.lemmatize(token)
                    for token in tokens
                    if token not in self.stop_words and len(token) > 1
                ]
                text = ' '.join(tokens)
            except Exception as e:
                logger.warning(f"NLTK tokenization failed: {e}")

        return text

    def extract_features(self, text: str) -> dict:
        """Extract metadata features from raw text."""
        features = {
            'char_count': len(text),
            'word_count': len(text.split()),
            'url_count': len(re.findall(r'http\S+|www\S+|https\S+', text, re.IGNORECASE)),
            'short_url_count': len(re.findall(
                r'(bit\.ly|tinyurl|goo\.gl|t\.co|ow\.ly|buff\.ly|adf\.ly|short\.io)',
                text, re.IGNORECASE)),
            'phone_count': len(re.findall(r'(\+?\d[\d\s\-().]{7,}\d)', text)),
            'email_count': len(re.findall(r'\S+@\S+', text)),
            'exclamation_count': text.count('!'),
            'question_count': text.count('?'),
            'caps_ratio': sum(1 for c in text if c.isupper()) / max(len(text), 1),
            'digit_ratio': sum(1 for c in text if c.isdigit()) / max(len(text), 1),
            'currency_symbols': len(re.findall(r'[$£€¥₹]', text)),
        }
        return features


# Singleton instance
preprocessor = TextPreprocessor()
