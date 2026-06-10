"""
core/preprocessor.py
Data preprocessing — date formatting, normalization,
categorical encoding, and string trimming.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional


class DataPreprocessor:
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.report: Dict[str, Any] = {
            "steps": [],
            "normalized_columns": [],
            "encoded_columns": [],
            "date_columns_formatted": [],
        }

    # ------------------------------------------------------------------
    # 1. Date formatting
    # ------------------------------------------------------------------
    def format_dates(self):
        date_cols = self.df.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]"]).columns.tolist()
        # Also try to detect string columns that look like dates
        for col in self.df.select_dtypes(include=["object"]).columns:
            sample = self.df[col].dropna().head(20)
            try:
                converted = pd.to_datetime(sample, errors="coerce")
                if converted.notna().sum() / max(len(sample), 1) > 0.7:
                    self.df[col] = pd.to_datetime(self.df[col], errors="coerce")
                    date_cols.append(col)
            except Exception:
                pass

        formatted = []
        for col in date_cols:
            try:
                self.df[col] = pd.to_datetime(self.df[col], errors="coerce").dt.strftime("%Y-%m-%d")
                formatted.append(col)
            except Exception:
                pass

        self.report["date_columns_formatted"] = formatted
        self.report["steps"].append({
            "step": "Date Formatting",
            "detail": f"Formatted {len(formatted)} date column(s) to ISO 8601 (YYYY-MM-DD): {formatted}.",
        })
        return self

    # ------------------------------------------------------------------
    # 2. Normalization
    # ------------------------------------------------------------------
    def normalize(self, method: str = "minmax", columns: Optional[List[str]] = None):
        """
        method: 'minmax' | 'zscore'
        columns: specific columns to normalize (None = all numeric)
        """
        numeric_cols = (
            columns
            if columns
            else self.df.select_dtypes(include=[np.number]).columns.tolist()
        )
        normalized = []
        for col in numeric_cols:
            if col not in self.df.columns:
                continue
            col_data = self.df[col].astype(float)
            if method == "minmax":
                col_min, col_max = col_data.min(), col_data.max()
                if col_max != col_min:
                    self.df[col] = (col_data - col_min) / (col_max - col_min)
                    normalized.append(col)
            elif method == "zscore":
                col_std = col_data.std()
                if col_std != 0:
                    self.df[col] = (col_data - col_data.mean()) / col_std
                    normalized.append(col)

        self.report["normalized_columns"] = normalized
        self.report["steps"].append({
            "step": "Normalization",
            "detail": f"Applied {method} normalization to {len(normalized)} column(s): {normalized}.",
        })
        return self

    # ------------------------------------------------------------------
    # 3. Categorical encoding
    # ------------------------------------------------------------------
    def encode_categoricals(self, max_cardinality: int = 10):
        """One-hot encode text columns with ≤ max_cardinality unique values."""
        text_cols = self.df.select_dtypes(include=["object"]).columns
        to_encode = [
            col for col in text_cols
            if self.df[col].nunique() <= max_cardinality
        ]
        if to_encode:
            self.df = pd.get_dummies(self.df, columns=to_encode, drop_first=False)
            self.report["encoded_columns"] = to_encode
            self.report["steps"].append({
                "step": "Categorical Encoding",
                "detail": f"One-hot encoded {len(to_encode)} column(s): {to_encode}.",
            })
        else:
            self.report["steps"].append({
                "step": "Categorical Encoding",
                "detail": "No low-cardinality categorical columns found for encoding.",
            })
        return self

    # ------------------------------------------------------------------
    # 4. String cleaning
    # ------------------------------------------------------------------
    def clean_strings(self):
        import re
        text_cols = self.df.select_dtypes(include=["object"]).columns
        for col in text_cols:
            # Remove leading/trailing whitespace and collapse internal spaces
            self.df[col] = self.df[col].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
            # Remove special characters except common punctuation
            self.df[col] = self.df[col].str.replace(r"[^\w\s,.\-/()'\"@]", "", regex=True)
        self.report["steps"].append({
            "step": "String Cleaning",
            "detail": f"Trimmed whitespace and special characters in {len(list(text_cols))} text column(s).",
        })
        return self

    # ------------------------------------------------------------------
    # Final result
    # ------------------------------------------------------------------
    def get_result(self):
        return self.df, self.report
