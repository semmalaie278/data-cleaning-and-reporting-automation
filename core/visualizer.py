"""
core/visualizer.py
Interactive chart generation using Plotly.
Returns JSON-serializable chart specs for Plotly.js on the frontend.
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.utils import PlotlyJSONEncoder
import json
from typing import Dict, Any, List, Optional


COLORS = [
    "#7c3aed", "#06b6d4", "#f59e0b", "#10b981",
    "#ef4444", "#8b5cf6", "#ec4899", "#3b82f6",
]

LAYOUT_DEFAULTS = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(15,17,23,0.6)",
    font=dict(color="#e2e8f0", family="Inter, sans-serif", size=12),
    margin=dict(l=40, r=40, t=50, b=40),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="rgba(255,255,255,0.1)"),
    xaxis=dict(gridcolor="rgba(255,255,255,0.05)", linecolor="rgba(255,255,255,0.1)"),
    yaxis=dict(gridcolor="rgba(255,255,255,0.05)", linecolor="rgba(255,255,255,0.1)"),
)


def _to_json(fig) -> str:
    return json.dumps(fig, cls=PlotlyJSONEncoder)


class DataVisualizer:
    def __init__(self, df: pd.DataFrame):
        self.df = df

    def generate_all_charts(self) -> Dict[str, Any]:
        charts = {}
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        text_cols = self.df.select_dtypes(include=["object"]).columns.tolist()
        datetime_cols = self.df.select_dtypes(include=["datetime64"]).columns.tolist()

        # Histograms for numeric columns (up to 6)
        if numeric_cols:
            charts["histograms"] = self.histograms(numeric_cols[:6])

        # Box plots
        if numeric_cols:
            charts["boxplots"] = self.boxplots(numeric_cols[:6])

        # Bar charts for categorical columns (up to 3)
        if text_cols:
            charts["bar_charts"] = [self.bar_chart(col) for col in text_cols[:3]]

        # Pie charts for low-cardinality categorical columns
        pie_cols = [c for c in text_cols if self.df[c].nunique() <= 8]
        if pie_cols:
            charts["pie_charts"] = [self.pie_chart(col) for col in pie_cols[:2]]

        # Correlation heatmap
        if len(numeric_cols) >= 2:
            charts["correlation_heatmap"] = self.correlation_heatmap(numeric_cols)

        # Line chart for time-series
        if datetime_cols and numeric_cols:
            charts["line_chart"] = self.line_chart(datetime_cols[0], numeric_cols[0])
        elif len(numeric_cols) >= 2:
            charts["line_chart"] = self.line_chart_index(numeric_cols[:3])

        # Scatter plot for top 2 numeric columns
        if len(numeric_cols) >= 2:
            charts["scatter"] = self.scatter(numeric_cols[0], numeric_cols[1])

        return charts

    # ------------------------------------------------------------------
    def histograms(self, cols: List[str]) -> str:
        fig = go.Figure()
        for i, col in enumerate(cols):
            fig.add_trace(go.Histogram(
                x=self.df[col].dropna(),
                name=col,
                marker_color=COLORS[i % len(COLORS)],
                opacity=0.75,
                nbinsx=30,
            ))
        fig.update_layout(
            title="Distribution — Numeric Columns",
            barmode="overlay",
            **LAYOUT_DEFAULTS,
        )
        return _to_json(fig)

    def boxplots(self, cols: List[str]) -> str:
        fig = go.Figure()
        for i, col in enumerate(cols):
            fig.add_trace(go.Box(
                y=self.df[col].dropna(),
                name=col,
                marker_color=COLORS[i % len(COLORS)],
                line_color=COLORS[i % len(COLORS)],
                boxmean="sd",
            ))
        fig.update_layout(
            title="Box Plots — Outlier Visualization",
            **LAYOUT_DEFAULTS,
        )
        return _to_json(fig)

    def bar_chart(self, col: str) -> str:
        vc = self.df[col].value_counts().head(20).reset_index()
        vc.columns = [col, "count"]
        fig = px.bar(
            vc, x=col, y="count",
            title=f"Frequency — {col}",
            color_discrete_sequence=COLORS,
        )
        fig.update_layout(**LAYOUT_DEFAULTS)
        return _to_json(fig)

    def pie_chart(self, col: str) -> str:
        vc = self.df[col].value_counts().head(10)
        fig = go.Figure(go.Pie(
            labels=vc.index.tolist(),
            values=vc.values.tolist(),
            hole=0.4,
            marker=dict(colors=COLORS),
            textinfo="label+percent",
        ))
        fig.update_layout(
            title=f"Distribution — {col}",
            **LAYOUT_DEFAULTS,
        )
        return _to_json(fig)

    def correlation_heatmap(self, cols: List[str]) -> str:
        corr = self.df[cols].corr().round(3)
        fig = go.Figure(go.Heatmap(
            z=corr.values.tolist(),
            x=list(corr.columns),
            y=list(corr.index),
            colorscale=[
                [0.0, "#06b6d4"],
                [0.5, "#1e1b4b"],
                [1.0, "#7c3aed"],
            ],
            text=corr.values.round(2).tolist(),
            texttemplate="%{text}",
            showscale=True,
            zmin=-1,
            zmax=1,
        ))
        fig.update_layout(
            title="Correlation Heatmap",
            **LAYOUT_DEFAULTS,
        )
        return _to_json(fig)

    def line_chart(self, date_col: str, value_col: str) -> str:
        sorted_df = self.df[[date_col, value_col]].dropna().sort_values(date_col)
        fig = go.Figure(go.Scatter(
            x=sorted_df[date_col],
            y=sorted_df[value_col],
            mode="lines+markers",
            line=dict(color=COLORS[0], width=2),
            marker=dict(size=4),
            name=value_col,
        ))
        fig.update_layout(
            title=f"{value_col} over {date_col}",
            **LAYOUT_DEFAULTS,
        )
        return _to_json(fig)

    def line_chart_index(self, cols: List[str]) -> str:
        fig = go.Figure()
        for i, col in enumerate(cols):
            series = self.df[col].dropna().reset_index(drop=True)
            fig.add_trace(go.Scatter(
                x=list(range(len(series))),
                y=series.tolist(),
                mode="lines",
                name=col,
                line=dict(color=COLORS[i % len(COLORS)], width=2),
            ))
        fig.update_layout(
            title="Numeric Trends (by Row Index)",
            **LAYOUT_DEFAULTS,
        )
        return _to_json(fig)

    def scatter(self, x_col: str, y_col: str) -> str:
        sub = self.df[[x_col, y_col]].dropna()
        fig = go.Figure(go.Scatter(
            x=sub[x_col].tolist(),
            y=sub[y_col].tolist(),
            mode="markers",
            marker=dict(
                color=sub[y_col].tolist(),
                colorscale=[[0, COLORS[0]], [1, COLORS[1]]],
                size=8,
                opacity=0.75,
                showscale=True,
            ),
            name=f"{x_col} vs {y_col}",
        ))
        fig.update_layout(
            title=f"Scatter — {x_col} vs {y_col}",
            xaxis_title=x_col,
            yaxis_title=y_col,
            **LAYOUT_DEFAULTS,
        )
        return _to_json(fig)
