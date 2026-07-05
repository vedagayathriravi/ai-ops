"""Isolation Forest feature engineering and business anomaly classification."""

from datetime import datetime, timezone
from typing import Any

import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.repositories.anomalies import AnomalyRepository


class AnomalyService:
    """Detect operational outliers from processed commerce data."""

    def __init__(
        self,
        repository: AnomalyRepository,
        contamination: float,
        min_samples: int,
        max_results: int,
    ) -> None:
        if not 0 < contamination <= 0.5:
            raise ValueError("Anomaly contamination must be between 0 and 0.5")
        self._repository = repository
        self._contamination = contamination
        self._min_samples = min_samples
        self._max_results = max_results

    @staticmethod
    def _first(frame: pd.DataFrame, candidates: tuple[str, ...]) -> str | None:
        return next((column for column in candidates if column in frame.columns), None)

    def _score(
        self, frame: pd.DataFrame, features: list[str]
    ) -> tuple[pd.DataFrame, str | None]:
        usable = frame.dropna(subset=features).copy()
        if len(usable) < self._min_samples:
            return usable, f"At least {self._min_samples} observations are required"
        if all(usable[column].nunique() <= 1 for column in features):
            usable["is_anomaly"] = False
            usable["anomaly_score"] = 0.0
            return usable, None
        model = Pipeline(
            [
                ("scale", StandardScaler()),
                (
                    "isolation_forest",
                    IsolationForest(
                        n_estimators=200,
                        contamination=self._contamination,
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        )
        values = usable[features]
        predictions = model.fit_predict(values)
        usable["is_anomaly"] = predictions == -1
        usable["anomaly_score"] = -model.decision_function(values)
        return usable, None

    @staticmethod
    def _unavailable(name: str, reason: str, observations: int = 0) -> dict[str, Any]:
        return {
            "name": name,
            "available": False,
            "reason": reason,
            "observations": observations,
            "anomalies": [],
        }

    @staticmethod
    def _daily(
        frame: pd.DataFrame, timestamp: str, value: str, aggregation: str
    ) -> pd.DataFrame:
        working = frame[[timestamp, value]].copy()
        working[timestamp] = pd.to_datetime(working[timestamp], errors="coerce", utc=True)
        working[value] = pd.to_numeric(working[value], errors="coerce")
        working = working.dropna()
        working["period"] = working[timestamp].dt.floor("D")
        return (
            working.groupby("period", as_index=False)[value]
            .agg(aggregation)
            .sort_values("period")
        )

    def _time_detector(
        self,
        name: str,
        daily: pd.DataFrame,
        metric: str,
        direction: str,
    ) -> dict[str, Any]:
        scored, reason = self._score(daily, [metric])
        if reason:
            return self._unavailable(name, reason, len(scored))
        median = float(scored[metric].median())
        selected = scored[scored["is_anomaly"]]
        if direction == "high":
            selected = selected[selected[metric] > median]
        elif direction == "low":
            selected = selected[selected[metric] < median]
        selected = selected.nlargest(self._max_results, "anomaly_score")
        anomalies = [
            {
                "label": row.period.date().isoformat(),
                "metric": metric,
                "value": float(getattr(row, metric)),
                "anomaly_score": float(row.anomaly_score),
                "details": {"direction": direction, "baseline_median": median},
            }
            for row in selected.itertuples(index=False)
        ]
        return {
            "name": name,
            "available": True,
            "reason": None,
            "observations": len(scored),
            "anomalies": anomalies,
        }

    def _delivery(self, orders: pd.DataFrame) -> dict[str, Any]:
        timestamp = self._first(orders, ("order_purchase_timestamp",))
        if timestamp is None or "delivery_days" not in orders:
            return self._unavailable("delivery_spikes", "Delivery timestamp or duration is missing")
        daily = self._daily(orders, timestamp, "delivery_days", "mean")
        return self._time_detector("delivery_spikes", daily, "delivery_days", "high")

    def _revenue(self, orders: pd.DataFrame) -> dict[str, Any]:
        timestamp = self._first(orders, ("order_purchase_timestamp",))
        amount = self._first(orders, ("revenue", "payment_value", "total_amount", "price"))
        if timestamp is None or amount is None:
            return self._unavailable("revenue_anomalies", "Timestamp or monetary data is missing")
        daily = self._daily(orders, timestamp, amount, "sum").rename(columns={amount: "revenue"})
        return self._time_detector("revenue_anomalies", daily, "revenue", "both")

    def _ratings(self, reviews: pd.DataFrame) -> dict[str, Any]:
        timestamp = self._first(
            reviews, ("unixReviewTime", "review_date", "reviewTime", "review_timestamp")
        )
        rating = self._first(reviews, ("rating", "overall", "star_rating"))
        if timestamp is None or rating is None:
            return self._unavailable("rating_drops", "Review timestamp or rating is missing")
        daily = self._daily(reviews, timestamp, rating, "mean").rename(columns={rating: "rating"})
        return self._time_detector("rating_drops", daily, "rating", "low")

    def _sellers(self, orders: pd.DataFrame) -> dict[str, Any]:
        if "seller_id" not in orders:
            return self._unavailable("seller_issues", "seller_id is missing from processed orders")
        working = orders.copy()
        working["delay_days"] = pd.to_numeric(working.get("delay_days"), errors="coerce")
        if "is_late" in working:
            working["late_numeric"] = working["is_late"].astype("boolean").astype("Float64")
        else:
            working["late_numeric"] = working["delay_days"].gt(0).astype(float)
        sellers = (
            working.groupby("seller_id", as_index=False)
            .agg(
                average_delay_days=("delay_days", "mean"),
                late_rate=("late_numeric", "mean"),
                order_count=("seller_id", "size"),
            )
            .dropna(subset=["average_delay_days", "late_rate"])
        )
        scored, reason = self._score(sellers, ["average_delay_days", "late_rate", "order_count"])
        if reason:
            return self._unavailable("seller_issues", reason, len(scored))
        delay_median = scored["average_delay_days"].median()
        late_median = scored["late_rate"].median()
        selected = scored[
            scored["is_anomaly"]
            & (
                (scored["average_delay_days"] > delay_median)
                | (scored["late_rate"] > late_median)
            )
        ]
        selected = selected.nlargest(self._max_results, "anomaly_score")
        anomalies = [
            {
                "label": str(row.seller_id),
                "metric": "late_rate",
                "value": float(row.late_rate),
                "anomaly_score": float(row.anomaly_score),
                "details": {
                    "average_delay_days": float(row.average_delay_days),
                    "order_count": int(row.order_count),
                },
            }
            for row in selected.itertuples(index=False)
        ]
        return {
            "name": "seller_issues",
            "available": True,
            "reason": None,
            "observations": len(scored),
            "anomalies": anomalies,
        }

    def _returns(self, orders: pd.DataFrame) -> dict[str, Any]:
        if "order_status" not in orders or "order_purchase_timestamp" not in orders:
            return self._unavailable("return_spikes", "Order status or timestamp is missing")
        working = orders[["order_purchase_timestamp", "order_status"]].copy()
        working["period"] = pd.to_datetime(
            working["order_purchase_timestamp"], errors="coerce", utc=True
        ).dt.floor("D")
        statuses = working["order_status"].astype("string").str.lower()
        working["is_return"] = statuses.str.contains("return|refund", regex=True, na=False).astype(int)
        if not working["is_return"].any():
            return self._unavailable("return_spikes", "No return or refund records are present")
        daily = (
            working.dropna(subset=["period"])
            .groupby("period", as_index=False)
            .agg(return_rate=("is_return", "mean"), return_count=("is_return", "sum"))
        )
        scored, reason = self._score(daily, ["return_rate", "return_count"])
        if reason:
            return self._unavailable("return_spikes", reason, len(scored))
        median = scored["return_rate"].median()
        selected = scored[scored["is_anomaly"] & (scored["return_rate"] > median)]
        selected = selected.nlargest(self._max_results, "anomaly_score")
        anomalies = [
            {
                "label": row.period.date().isoformat(),
                "metric": "return_rate",
                "value": float(row.return_rate),
                "anomaly_score": float(row.anomaly_score),
                "details": {"return_count": int(row.return_count)},
            }
            for row in selected.itertuples(index=False)
        ]
        return {
            "name": "return_spikes",
            "available": True,
            "reason": None,
            "observations": len(scored),
            "anomalies": anomalies,
        }

    def detect(self, category: str | None = None) -> dict[str, Any]:
        """Run all requested detectors over a consistent repository snapshot."""
        order_rows, _ = self._repository.orders()
        review_rows, _ = self._repository.reviews()
        orders = pd.DataFrame.from_records(order_rows)
        reviews = pd.DataFrame.from_records(review_rows)
        detectors = {
            "delivery_spikes": lambda: self._delivery(orders),
            "revenue_anomalies": lambda: self._revenue(orders),
            "rating_drops": lambda: self._ratings(reviews),
            "seller_issues": lambda: self._sellers(orders),
            "return_spikes": lambda: self._returns(orders),
        }
        names = [category] if category else list(detectors)
        return {
            "generated_at": datetime.now(timezone.utc),
            "categories": [detectors[name]() for name in names],
        }
