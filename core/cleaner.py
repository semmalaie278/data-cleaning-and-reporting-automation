"""
core/cleaner.py
Data cleaning pipeline — handles missing values, duplicates,
text standardization, dtype conversion, and outlier detection.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List


class DataCleaner:
    def __init__(self, df: pd.DataFrame):
        self.original_df = df.copy()
        self.df = df.copy()
        self.report: Dict[str, Any] = {
            "original_shape": df.shape,
            "steps": [],
            "missing_before": {},
            "missing_after": {},
            "duplicates_removed": 0,
            "outliers_removed": 0,
            "dtype_conversions": [],
            "text_standardizations": [],
        }

    # ------------------------------------------------------------------
    # 1. Missing value handling
    # ------------------------------------------------------------------
    def handle_missing_values(self, strategy: str = "mean", per_column: Dict[str, str] = None):
        """
        strategy: global fallback — 'mean' | 'median' | 'mode' | 'drop'
        per_column: optional dict {col_name: strategy} for per-column overrides
        """
        before = self.df.isnull().sum().to_dict()
        self.report["missing_before"] = {k: int(v) for k, v in before.items() if v > 0}

        per_column = per_column or {}

        for col in self.df.columns:
            col_strategy = per_column.get(col, strategy)
            missing_count = self.df[col].isnull().sum()
            if missing_count == 0:
                continue

            if col_strategy == "drop":
                self.df = self.df.dropna(subset=[col])
            elif col_strategy == "mean" and pd.api.types.is_numeric_dtype(self.df[col]):
                fill_val = self.df[col].mean()
                self.df[col] = self.df[col].fillna(round(fill_val, 4))
            elif col_strategy == "median" and pd.api.types.is_numeric_dtype(self.df[col]):
                fill_val = self.df[col].median()
                self.df[col] = self.df[col].fillna(round(fill_val, 4))
            elif col_strategy == "mode" or not pd.api.types.is_numeric_dtype(self.df[col]):
                fill_val = self.df[col].mode()
                if len(fill_val) > 0:
                    self.df[col] = self.df[col].fillna(fill_val[0])
            else:
                # Fallback: drop rows with missing in this column
                self.df = self.df.dropna(subset=[col])

        after = self.df.isnull().sum().to_dict()
        self.report["missing_after"] = {k: int(v) for k, v in after.items() if v > 0}
        total_filled = sum(before.values()) - sum(after.values())
        self.report["steps"].append({
            "step": "Missing Value Handling",
            "detail": f"Filled/removed {int(total_filled)} missing cells using strategy '{strategy}'.",
        })
        return self

    # ------------------------------------------------------------------
    # 2. Duplicate removal
    # ------------------------------------------------------------------
    def remove_duplicates(self):
        before = len(self.df)
        self.df = self.df.drop_duplicates()
        removed = before - len(self.df)
        self.report["duplicates_removed"] = removed
        self.report["steps"].append({
            "step": "Duplicate Removal",
            "detail": f"Removed {removed} duplicate row(s). {len(self.df)} rows remain.",
        })
        return self

    # ------------------------------------------------------------------
    # 3. Text standardization
    # ------------------------------------------------------------------
    def standardize_text(self):
        text_cols = self.df.select_dtypes(include=["object"]).columns.tolist()
        standardized = []
        for col in text_cols:
            # Strip whitespace and special leading/trailing chars
            self.df[col] = self.df[col].astype(str).str.strip()
            # Detect if column looks like a categorical with mixed case
            try:
                unique_lower = self.df[col].str.lower().nunique()
                unique_orig = self.df[col].nunique()
                if unique_lower < unique_orig:
                    # Normalize to Title Case
                    self.df[col] = self.df[col].str.title()
                    standardized.append(col)
            except Exception:
                pass
        self.report["text_standardizations"] = standardized
        self.report["steps"].append({
            "step": "Text Standardization",
            "detail": (
                f"Standardized case in {len(standardized)} column(s): {standardized}."
                if standardized else "No mixed-case text columns detected."
            ),
        })
        return self

    # ------------------------------------------------------------------
    # 4. Automatic dtype conversion
    # ------------------------------------------------------------------
    def convert_dtypes(self):
        conversions = []
        for col in self.df.columns:
            original_dtype = str(self.df[col].dtype)
            # Try numeric conversion
            if self.df[col].dtype == object:
                # Try numeric first
                try:
                    converted = pd.to_numeric(self.df[col].astype(str).str.replace(",", "").str.strip(), errors="coerce")
                    if converted.notna().sum() / max(len(self.df), 1) > 0.8:
                        self.df[col] = converted
                        conversions.append({"column": col, "from": original_dtype, "to": str(self.df[col].dtype)})
                        continue
                except Exception:
                    pass
                # Try datetime
                try:
                    converted_dt = pd.to_datetime(self.df[col], errors="coerce")
                    if converted_dt.notna().sum() / max(len(self.df), 1) > 0.8:
                        self.df[col] = converted_dt
                        conversions.append({"column": col, "from": original_dtype, "to": "datetime64"})
                except Exception:
                    pass
        self.report["dtype_conversions"] = conversions
        self.report["steps"].append({
            "step": "Data Type Conversion",
            "detail": (
                f"Converted {len(conversions)} column(s): "
                + ", ".join(f"{c['column']} ({c['from']}→{c['to']})" for c in conversions)
                if conversions else "No dtype conversions needed."
            ),
        })
        return self

    # ------------------------------------------------------------------
    # 5. Outlier detection / removal
    # ------------------------------------------------------------------
    def handle_outliers(self, remove: bool = False, iqr_factor: float = 1.5):
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        outlier_info: List[Dict] = []
        rows_removed = 0

        mask_outlier = pd.Series([False] * len(self.df), index=self.df.index)
        for col in numeric_cols:
            Q1 = self.df[col].quantile(0.25)
            Q3 = self.df[col].quantile(0.75)
            IQR = Q3 - Q1
            lower = Q1 - iqr_factor * IQR
            upper = Q3 + iqr_factor * IQR
            col_outliers = ((self.df[col] < lower) | (self.df[col] > upper)).sum()
            outlier_info.append({
                "column": col,
                "count": int(col_outliers),
                "lower_bound": round(float(lower), 4),
                "upper_bound": round(float(upper), 4),
            })
            if remove:
                mask_outlier |= (self.df[col] < lower) | (self.df[col] > upper)

        if remove:
            rows_removed = int(mask_outlier.sum())
            self.df = self.df[~mask_outlier].copy()
            self.report["outliers_removed"] = rows_removed

        self.report["outlier_info"] = outlier_info
        self.report["steps"].append({
            "step": "Outlier Detection",
            "detail": (
                f"Detected outliers via IQR (factor={iqr_factor}). "
                + (f"Removed {rows_removed} outlier row(s)." if remove else "Outliers flagged but not removed.")
            ),
        })
        return self

    # ------------------------------------------------------------------
    # Final result
    # ------------------------------------------------------------------
    def get_result(self):
        self.report["cleaned_shape"] = self.df.shape
        self.report["rows_removed_total"] = self.original_df.shape[0] - self.df.shape[0]
        return self.df, self.report
