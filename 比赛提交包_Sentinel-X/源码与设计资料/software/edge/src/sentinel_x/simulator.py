from __future__ import annotations

from dataclasses import asdict

from sentinel_x.domain import ControlInputs, EvidenceVector
from sentinel_x.runtime import SentinelRuntime


def available_scenarios() -> tuple[str, ...]:
    return ("normal", "screen_flame", "real_fire", "ai_link_loss", "sensor_fault")


def scenario_steps(name: str) -> list[tuple[EvidenceVector, ControlInputs]]:
    normal = EvidenceVector(
        vision_flame=0.03,
        thermal_anomaly=0.05,
        smoke_trend=0.05,
        gas_trend=0.08,
        audio_anomaly=0.05,
    )
    if name == "normal":
        return [(normal, ControlInputs()) for _ in range(12)]
    if name == "screen_flame":
        candidate = EvidenceVector(
            vision_flame=0.92,
            thermal_anomaly=0.08,
            smoke_trend=0.04,
            gas_trend=0.05,
            audio_anomaly=0.05,
            spatial_consistency=0.10,
            temporal_consistency=0.35,
        )
        return [(normal, ControlInputs())] * 2 + [(candidate, ControlInputs())] * 8
    if name == "real_fire":
        suspect = EvidenceVector(
            vision_flame=0.65,
            thermal_anomaly=0.55,
            smoke_trend=0.35,
            gas_trend=0.30,
            audio_anomaly=0.10,
            spatial_consistency=0.65,
            temporal_consistency=0.55,
        )
        confirmed = EvidenceVector(
            vision_flame=0.93,
            thermal_anomaly=0.90,
            smoke_trend=0.85,
            gas_trend=0.72,
            audio_anomaly=0.35,
            spatial_consistency=0.92,
            temporal_consistency=0.95,
        )
        return (
            [(normal, ControlInputs())] * 2
            + [(suspect, ControlInputs())] * 3
            + [(confirmed, ControlInputs())] * 8
        )
    if name == "ai_link_loss":
        return [(normal, ControlInputs())] * 2 + [
            (normal, ControlInputs(ai_link_ok=False)) for _ in range(5)
        ]
    if name == "sensor_fault":
        degraded_thermal = EvidenceVector(
            vision_flame=0.72,
            thermal_anomaly=0.95,
            smoke_trend=0.12,
            thermal_quality=0.0,
            spatial_consistency=0.10,
        )
        return [(normal, ControlInputs())] * 2 + [
            (degraded_thermal, ControlInputs()) for _ in range(6)
        ]
    raise ValueError(f"unknown scenario: {name}")


def run_scenario(name: str) -> list[dict[str, object]]:
    runtime = SentinelRuntime()
    timeline: list[dict[str, object]] = []
    for index, (evidence, controls) in enumerate(scenario_steps(name)):
        result = runtime.process(evidence, controls)
        timeline.append(
            {
                "step": index,
                "risk": round(result.fusion.smoothed_risk, 4),
                "state": result.decision.current.name,
                "actions": int(result.decision.actions),
                "reason": result.decision.reason,
                "evidence_mask": int(result.fusion.evidence_mask),
                "explanation": result.fusion.explanation,
                "controls": asdict(controls),
            }
        )
    return timeline
