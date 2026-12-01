"""Simple keyword-based topic detection. Add your own topics to TOPIC_KEYWORDS."""
from __future__ import annotations

import re

TOPIC_KEYWORDS: dict[str, list[str]] = {
    "Hepatitis C (HCV)": ["hepatitis c", "hcv", "hepatitis", "liver fibrosis", "liver disease"],
    "Tuberculosis": ["tuberculosis", "tb", "mycobacterium", "chest x-ray", "chest radiograph"],
    "Computer Vision": ["computer vision", "image classification", "object detection", "segmentation",
                        "convolutional", "cnn", "vision transformer", "vit", "image recognition"],
    "Medical Imaging": ["medical image", "histopathology", "radiology", "mri", "ct scan", "x-ray", "pathology"],
    "Cyber Security": ["cyber", "security", "malware", "phishing", "intrusion detection", "botnet",
                       "ransomware", "threat", "attack", "vulnerability"],
    "Explainable AI": ["explainable", "xai", "shap", "lime", "grad-cam", "interpretability", "interpretable"],
    "NLP": ["natural language", "nlp", "language model", "text classification", "sentiment", "bert"],
    "Time-series Forecasting": ["forecast", "time series", "lstm", "irradiance", "prediction horizon"],
    "Speech Recognition": ["speech recognition", "asr", "whisper", "dialect"],
    "Blockchain": ["blockchain", "consensus protocol", "smart contract", "ledger"],
}


def count_keyword(text: str, keyword: str) -> int:
    return len(re.findall(rf"(?<![a-z0-9]){re.escape(keyword.lower())}(?![a-z0-9])", text.lower()))


def detect_topic(text: str) -> str:
    scores = {topic: sum(count_keyword(text, kw) for kw in kws) for topic, kws in TOPIC_KEYWORDS.items()}
    topic, best = max(scores.items(), key=lambda kv: kv[1])
    return topic if best > 0 else "Other"
