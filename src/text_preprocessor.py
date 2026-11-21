"""Reusable text cleaning utilities for SupportIQ.

This module performs conservative text normalization only.
It does not tokenize, remove stopwords, stem, lemmatize, vectorize,
split data, or train models.
"""
from __future__ import annotations

import html
import re
from typing import Any

import pandas as pd


def clean_text(value: Any) -> str:
    """Clean a ticket subject/body while preserving meaningful content."""
    if pd.isna(value):
        return ""

    text = html.unescape(str(value))

    # Convert literal escaped line breaks/tabs into spaces.
    text = re.sub(r"\\(?:n|r|t)+", " ", text)

    # Remove known template placeholders, not arbitrary bracketed content.
    text = re.sub(
        r"\[(?:your\s+name|name|your\s+email|email)\]",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    # Handle a malformed, unfinished signature placeholder at end of text,
    # e.g. "... regards, [your"
    text = re.sub(
        r"(?:,\s*)?\[(?:your|your\s+name|name)\s*$",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    # Convert HTML line breaks to spaces, then remove remaining HTML tags.
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)

    # Remove only the dataset's known anonymization tokens.
    text = re.sub(
        r"<(?:tel_num|acc_num|name|email)>",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    # Normalize whitespace and casing. Keep Unicode letters and punctuation.
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text


def preprocess_ticket_frame(
    frame: pd.DataFrame,
    text_columns: tuple[str, ...] = ("subject", "body"),
    target_columns: tuple[str, ...] = ("type", "queue", "priority"),
) -> pd.DataFrame:
    """Return a cleaned copy with a combined `text` field."""
    required = set(text_columns) | set(target_columns)
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    result = frame[list(text_columns + target_columns)].copy()

    for col in text_columns:
        result[col] = result[col].apply(clean_text)

    # Normalize label whitespace only; do not rename/re-map true labels.
    for col in target_columns:
        result[col] = result[col].astype("string").str.strip()

    result["text"] = (
        result["subject"].fillna("").astype(str)
        + " "
        + result["body"].fillna("").astype(str)
    ).str.replace(r"\s+", " ", regex=True).str.strip()

    return result
