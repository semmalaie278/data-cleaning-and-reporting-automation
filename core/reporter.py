"""
core/reporter.py
Statistical analysis, correlation matrix, and key insights generation.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List


class DataReporter:
    def __init__(self, original_df: pd.DataFrame, cleaned_df: pd.DataFrame):
        self.original = original_df
        self.df = cleaned_df

    def generate(self) -> Dict[str, Any]:
        report = {}
        report["overview"] = self._overview()
        report["missing_analysis"] = self._missing_analysis()
        report["dtype_summary"] = self._dtype_summary()
        report["statistical_summary"] = self._statistical_summary()
        report["correlation_matrix"] = self._correlation_matrix()
        report["insights"] = self._insights(report)
        report["column_profiles"] = self._column_profiles()
        return report

    # ------------------------------------------------------------------
    def _overview(self) -> Dict[str, Any]:
        return {
            "original_rows": int(self.original.shape[0]),
            "original_cols": int(self.original.shape[1]),
            "cleaned_rows": int(self.df.shape[0]),
            "cleaned_cols": int(self.df.shape[1]),
            "rows_removed": int(self.original.shape[0] - self.df.shape[0]),
            "columns": list(self.df.columns),
            "memory_usage_kb": round(self.df.memory_usage(deep=True).sum() / 1024, 2),
        }

    def _missing_analysis(self) -> List[Dict]:
        result = []
        for col in self.original.columns:
            missing = int(self.original[col].isnull().sum())
            total = int(self.original.shape[0])
            result.append({
                "column": col,
                "missing_count": missing,
                "missing_pct": round(missing / total * 100, 2) if total > 0 else 0,
                "present_count": total - missing,
            })
        return result

    def _dtype_summary(self) -> List[Dict]:
        result = []
        for col in self.df.columns:
            dtype = str(self.df[col].dtype)
            kind = "Numeric" if pd.api.types.is_numeric_dtype(self.df[col]) else (
                "DateTime" if pd.api.types.is_datetime64_any_dtype(self.df[col]) else "Text/Categorical"
            )
            result.append({
                "column": col,
                "dtype": dtype,
                "kind": kind,
                "unique_values": int(self.df[col].nunique()),
                "non_null": int(self.df[col].notna().sum()),
            })
        return result

    def _statistical_summary(self) -> Dict[str, Any]:
        numeric_df = self.df.select_dtypes(include=[np.number])
        if numeric_df.empty:
            return {}
        desc = numeric_df.describe().round(4)
        result = {}
        for col in desc.columns:
            result[col] = {k: (float(v) if not np.isnan(v) else None) for k, v in desc[col].items()}
            # Add skewness and kurtosis
            result[col]["skewness"] = round(float(self.df[col].skew()), 4)
            result[col]["kurtosis"] = round(float(self.df[col].kurt()), 4)
        return result

    def _correlation_matrix(self) -> Dict[str, Any]:
        numeric_df = self.df.select_dtypes(include=[np.number])
        if numeric_df.shape[1] < 2:
            return {}
        corr = numeric_df.corr().round(4)
        # Replace NaN with None for JSON serialization
        corr_clean = corr.where(pd.notna(corr), None)
        return {
            "columns": list(corr.columns),
            "matrix": corr_clean.values.tolist(),
        }

    def _column_profiles(self) -> List[Dict]:
        profiles = []
        for col in self.df.columns:
            profile: Dict[str, Any] = {"column": col}
            series = self.df[col].dropna()
            profile["null_count"] = int(self.df[col].isnull().sum())
            profile["unique_count"] = int(series.nunique())
            profile["sample_values"] = [str(v) for v in series.head(5).tolist()]

            if pd.api.types.is_numeric_dtype(series):
                profile["type"] = "numeric"
                profile["min"] = float(series.min()) if len(series) > 0 else None
                profile["max"] = float(series.max()) if len(series) > 0 else None
                profile["mean"] = round(float(series.mean()), 4) if len(series) > 0 else None
                profile["std"] = round(float(series.std()), 4) if len(series) > 0 else None
            elif pd.api.types.is_datetime64_any_dtype(series):
                profile["type"] = "datetime"
                profile["min"] = str(series.min()) if len(series) > 0 else None
                profile["max"] = str(series.max()) if len(series) > 0 else None
            else:
                profile["type"] = "categorical"
                vc = series.value_counts().head(5)
                profile["top_values"] = [{"value": str(k), "count": int(v)} for k, v in vc.items()]

            profiles.append(profile)
        return profiles

    def _insights(self, report: Dict) -> List[str]:
        insights = []
        overview = report["overview"]

        # Rows removed
        if overview["rows_removed"] > 0:
            pct = round(overview["rows_removed"] / overview["original_rows"] * 100, 1)
            insights.append(f"🧹 {overview['rows_removed']} rows ({pct}%) were removed during cleaning.")

        # High missing value columns
        for m in report["missing_analysis"]:
            if m["missing_pct"] > 30:
                insights.append(
                    f"⚠️ Column '{m['column']}' has {m['missing_pct']}% missing values — consider dropping it."
                )
            elif m["missing_pct"] > 10:
                insights.append(
                    f"📊 Column '{m['column']}' has {m['missing_pct']}% missing values."
                )

        # High correlation pairs
        corr = report.get("correlation_matrix", {})
        if corr:
            cols = corr["columns"]
            matrix = corr["matrix"]
            for i in range(len(cols)):
                for j in range(i + 1, len(cols)):
                    val = matrix[i][j]
                    if val is not None and abs(val) >= 0.8:
                        insights.append(
                            f"🔗 Strong correlation ({val:.2f}) between '{cols[i]}' and '{cols[j]}'."
                        )

        # Skewed columns
        for col, stats in report.get("statistical_summary", {}).items():
            skew = stats.get("skewness")
            if skew is not None and abs(skew) > 1.5:
                direction = "positively" if skew > 0 else "negatively"
                insights.append(
                    f"📈 Column '{col}' is heavily {direction} skewed (skewness={skew:.2f})."
                )

        if not insights:
            insights.append("✅ Dataset looks clean with no major issues detected.")

        return insights
