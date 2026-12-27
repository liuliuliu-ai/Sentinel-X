from __future__ import annotations

from math import exp

from sentinel_x.domain import EvidenceVector, FusionResult
from sentinel_x.protocol import Evidence


class RiskFusion:
    """Quality-aware, explainable fusion with temporal smoothing."""

    _weights = {
        "vision_flame": 1.8,
        "thermal_anomaly": 1.6,
        "smoke_trend": 1.4,
        "gas_trend": 0.8,
        "audio_anomaly": 0.6,
    }
    _labels = {
        "vision_flame": "visual flame candidate",
        "thermal_anomaly": "persistent thermal anomaly",
        "smoke_trend": "smoke trend increasing",
        "gas_trend": "gas/VOC trend increasing",
        "audio_anomaly": "abnormal acoustic event",
    }

    def __init__(self, smoothing_alpha: float = 0.4) -> None:
        if not 0.0 < smoothing_alpha <= 1.0:
            raise ValueError("smoothing_alpha must be in range (0, 1]")
        self._alpha = smoothing_alpha
        self._smoothed_risk = 0.0

    def reset(self) -> None:
        self._smoothed_risk = 0.0

    @staticmethod
    def _sigmoid(value: float) -> float:
        return 1.0 / (1.0 + exp(-value))

    def evaluate(self, evidence: EvidenceVector) -> FusionResult:
        quality = {
            "vision_flame": evidence.vision_quality,
            "thermal_anomaly": evidence.thermal_quality,
            "smoke_trend": evidence.environment_quality,
            "gas_trend": evidence.environment_quality,
            "audio_anomaly": evidence.audio_quality,
        }
        scores = {name: float(getattr(evidence, name)) * quality[name] for name in self._weights}

        logit = -2.3 + sum(self._weights[name] * scores[name] for name in self._weights)
        logit += 0.8 * evidence.spatial_consistency
        logit += 0.7 * evidence.temporal_consistency
        strong_modalities = sum(score >= 0.6 for score in scores.values())
        if strong_modalities >= 2:
            logit += 0.5
        if evidence.manual_alarm:
            logit += 5.0

        raw_risk = self._sigmoid(logit)
        self._smoothed_risk = self._alpha * raw_risk + (1.0 - self._alpha) * self._smoothed_risk

        evidence_mask = Evidence.NONE
        if scores["vision_flame"] >= 0.5:
            evidence_mask |= Evidence.VISION
        if scores["thermal_anomaly"] >= 0.5:
            evidence_mask |= Evidence.THERMAL
        if max(scores["smoke_trend"], scores["gas_trend"]) >= 0.5:
            evidence_mask |= Evidence.ENVIRONMENT
        if scores["audio_anomaly"] >= 0.5:
            evidence_mask |= Evidence.AUDIO
        if evidence.manual_alarm:
            evidence_mask |= Evidence.MANUAL

        ranked = tuple(
            sorted(
                ((self._labels[name], score) for name, score in scores.items()),
                key=lambda item: item[1],
                reverse=True,
            )[:3]
        )
        explanation = self._explain(ranked, evidence, strong_modalities)
        return FusionResult(
            raw_risk=raw_risk,
            smoothed_risk=self._smoothed_risk,
            evidence_mask=evidence_mask,
            top_evidence=ranked,
            explanation=explanation,
        )

    @staticmethod
    def _explain(
        ranked: tuple[tuple[str, float], ...], evidence: EvidenceVector, strong_modalities: int
    ) -> str:
        if evidence.manual_alarm:
            return "Manual alarm input overrides automatic evidence weighting."
        active = [label for label, score in ranked if score >= 0.5]
        if strong_modalities >= 2:
            return "Multiple consistent signals: " + ", ".join(active)
        if active:
            return "Single-source candidate requires active review: " + active[0]
        return "No strong hazard evidence; continue low-power monitoring."
