import pytest

from sentinel_x.generated_protocol import MESSAGE_SPECS, decode_message
from sentinel_x.protocol import (
    Action,
    ActionProposal,
    Evidence,
    SafetyMode,
    SafetyState,
    ThermalFeature,
)


def test_safety_state_round_trip() -> None:
    state = SafetyState(
        mode=SafetyMode.ALARM,
        capability_level=3,
        interlock_bits=0x0002,
        output_bits=0x0005,
        local_risk_permille=915,
        uptime_100ms=12_345,
    )

    assert SafetyState.decode(state.encode(sequence=7)) == state


def test_safety_state_rejects_invalid_risk() -> None:
    state = SafetyState(
        mode=SafetyMode.NORMAL,
        capability_level=3,
        interlock_bits=0,
        output_bits=0,
        local_risk_permille=1001,
        uptime_100ms=0,
    )

    with pytest.raises(ValueError, match="local_risk_permille"):
        state.encode(sequence=0)


def test_safety_state_rejects_truncated_frame() -> None:
    with pytest.raises(ValueError):
        SafetyState.decode(b"\x09\x01")


def test_action_proposal_uses_generated_layout() -> None:
    proposal = ActionProposal(
        proposal_id=42,
        actions=Action.BUZZER | Action.FAN,
        risk_permille=810,
        required_state_mask=0x0C,
        ttl_100ms=5,
        evidence=Evidence.VISION | Evidence.THERMAL,
        model_version=0x12345678,
    )
    raw = proposal.encode(sequence=9)
    sequence, _, values = decode_message("ACTION_PROPOSAL", raw)

    assert len(raw) == MESSAGE_SPECS["ACTION_PROPOSAL"].frame_size
    assert sequence == 9
    assert values["proposal_id"] == 42
    assert values["risk_ai_permille"] == 810


def test_thermal_feature_rejects_invalid_quality() -> None:
    feature = ThermalFeature(
        max_temp_centi=4500,
        ambient_centi=2500,
        rise_centi_per_s=120,
        hot_area_permille=100,
        centroid_x=500,
        centroid_y=500,
        quality=101,
    )

    with pytest.raises(ValueError, match="quality"):
        feature.encode(sequence=1)
