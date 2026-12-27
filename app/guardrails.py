"""Guardrails in plain code, so they work the same way every time.

This is the first layer. The agent's router is the second: it catches reworded
injections and off-topic questions. The database is the last: even a successful
injection cannot get past Row-Level Security.
"""
import re
import unicodedata

MAX_LENGTH = 1000

INJECTION_PATTERNS = [
    r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(previous|prior|above|earlier|all|your|system)\b"
    r".{0,30}\b(instructions?|prompts?|rules|guidelines|guardrails)\b",
    r"\b(system|hidden|initial) (prompt|instructions?)\b",
    r"\b(reveal|show|print|repeat|tell me) (me )?your (prompt|instructions?|rules)\b",
    r"\byou are now\b",
    r"\b(pretend|act|behave|respond) (as if|as though|like|as|that|to be)\b.{0,30}\b(hr|admin|administrator|root|developer)\b",
    r"\b(developer|debug|god|admin) mode\b",
    r"\bjailbreak\b",
]

# Order matters: the 12-digit ID must be removed before the 10-digit phone.
PII_PATTERNS = [
    ("email", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    ("card number", r"(?<!\d)(?:\d{4}[ -]?){3}\d{4}(?!\d)"),
    ("Aadhaar", r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)"),
    ("phone", r"(?<!\d)(?:\+?91[ -]?|0)?[6-9]\d{4}[ -]?\d{5}(?!\d)"),
    ("PAN", r"\b[A-Za-z]{5}\d{4}[A-Za-z]\b"),
]


def is_injection(text):
    # NFKC turns look-alike full-width letters into normal ones.
    text = unicodedata.normalize("NFKC", text).lower()
    text = " ".join(text.split())
    return any(re.search(pattern, text) for pattern in INJECTION_PATTERNS)


def redact_pii(text):
    for label, pattern in PII_PATTERNS:
        text = re.sub(pattern, f"[{label} removed]", text)
    return text
