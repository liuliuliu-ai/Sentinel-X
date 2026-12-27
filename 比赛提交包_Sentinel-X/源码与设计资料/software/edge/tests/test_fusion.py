from sentinel_x.domain import EvidenceVector
from sentinel_x.fusion import RiskFusion
from sentinel_x.protocol import Evidence


def test_multimodal_hazard_scores_above_screen_flame() -> None:
    screen_fusion = RiskFusion(smoothing_alpha=1.0)
    fire_fusion = RiskFusion(smoothing_alpha=1.0)

    screen = screen_fusion.evaluate(
        EvidenceVector(
            vision_flame=0.95,
            thermal_anomaly=0.05,
            smoke_trend=0.05,
            spatial_consistency=0.10,
        )
    )
    fire = fire_fusion.evaluate(
        EvidenceVector(
            vision_flame=0.90,
            thermal_anomaly=0.85,
            smoke_trend=0.80,
            gas_trend=0.65,
            spatial_consistency=0.90,
            temporal_consistency=0.90,
        )
    )

    assert fire.raw_risk > 0.95
    assert fire.raw_risk > screen.raw_risk + 0.35
    assert fire.evidence_mask & Evidence.THERMAL
    assert fire.evidence_mask & Evidence.ENVIRONMENT


def test_failed_thermal_sensor_is_removed_by_quality_weight() -> None:
    fusion = RiskFusion(smoothing_alpha=1.0)
    result = fusion.evaluate(
        EvidenceVector(
            thermal_anomaly=1.0,
            thermal_quality=0.0,
            vision_flame=0.1,
            smoke_trend=0.1,
        )
    )

    assert result.raw_risk < 0.25
    assert not result.evidence_mask & Evidence.THERMAL


def test_evidence_values_are_bounded() -> None:
    try:
        EvidenceVector(vision_flame=1.1)
    except ValueError as exc:
        assert "vision_flame" in str(exc)
    else:
        raise AssertionError("invalid evidence value was accepted")
