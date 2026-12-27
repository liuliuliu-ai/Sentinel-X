from __future__ import annotations

from dataclasses import dataclass

from sentinel_x.protocol import Action, Evidence, SafetyMode


def _validate_unit_interval(name: str, value: float) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be in range 0.0..1.0")


@dataclass(frozen=True, slots=True)
class EvidenceVector:
    vision_flame: float = 0.0
    thermal_anomaly: float = 0.0
    smoke_trend: float = 0.0
    gas_trend: float = 0.0
    audio_anomaly: float = 0.0
    vision_quality: float = 1.0
    thermal_quality: float = 1.0
    environment_quality: float = 1.0
    audio_quality: float = 1.0
    spatial_consistency: float = 0.0
    temporal_consistency: float = 0.0
    manual_alarm: bool = False

    def __post_init__(self) -> None:
        for name in (
            "vision_flame",
            "thermal_anomaly",
            "smoke_trend",
            "gas_trend",
            "audio_anomaly",
            "vision_quality",
            "thermal_quality",
            "environment_quality",
            "audio_quality",
            "spatial_consistency",
            "temporal_consistency",
        ):
            _validate_unit_interval(name, float(getattr(self, name)))


@dataclass(frozen=True, slots=True)
class FusionResult:
    raw_risk: float
    smoothed_risk: float
    evidence_mask: Evidence
    top_evidence: tuple[tuple[str, float], ...]
    explanation: str


@dataclass(frozen=True, slots=True)
class ControlInputs:
    self_test_complete: bool = True
    ai_link_ok: bool = True
    hardware_fault: bool = False
    local_high_risk: bool = False
    acknowledge: bool = False
    reset: bool = False


@dataclass(frozen=True, slots=True)
class StateDecision:
    previous: SafetyMode
    current: SafetyMode
    actions: Action
    reason: str


@dataclass(frozen=True, slots=True)
class RuntimeResult:
    fusion: FusionResult
    decision: StateDecision
