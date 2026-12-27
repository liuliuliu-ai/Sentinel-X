from uuid import uuid4

import can

from sentinel_x.can_service import CanService, pad_can_fd_payload, trim_protocol_payload
from sentinel_x.generated_protocol import CAN_IDS
from sentinel_x.protocol import (
    Action,
    ActionProposal,
    ActionResult,
    AIHeartbeat,
    Evidence,
    RejectReason,
    SafetyMode,
    SafetyState,
)


def make_bus(channel: str) -> can.BusABC:
    return can.Bus(
        interface="virtual",
        channel=channel,
        receive_own_messages=False,
        fd=True,
    )


def test_can_fd_padding_and_trimming() -> None:
    raw = bytes(range(17))
    padded = pad_can_fd_payload(raw)

    assert len(padded) == 20
    assert trim_protocol_payload("ACTION_PROPOSAL", padded) == raw


def test_virtual_bus_heartbeat_state_and_action_result() -> None:
    channel = f"sentinel-x-test-{uuid4()}"
    edge_bus = make_bus(channel)
    mcu_bus = make_bus(channel)
    service = CanService(edge_bus)
    try:
        snapshot = service.tick(now=10.0)
        assert snapshot.mcu_link_ok is False

        heartbeat_message = mcu_bus.recv(timeout=0.2)
        assert heartbeat_message is not None
        assert heartbeat_message.arbitration_id == CAN_IDS["AI_HEARTBEAT"]
        heartbeat = AIHeartbeat.decode(
            trim_protocol_payload("AI_HEARTBEAT", bytes(heartbeat_message.data))
        )
        assert heartbeat.model_version == 0x0001_0000

        state = SafetyState(
            mode=SafetyMode.NORMAL,
            capability_level=3,
            interlock_bits=0,
            output_bits=0,
            local_risk_permille=120,
            uptime_100ms=100,
        )
        mcu_bus.send(
            can.Message(
                arbitration_id=CAN_IDS["SAFETY_STATE"],
                is_extended_id=False,
                is_fd=True,
                bitrate_switch=True,
                data=pad_can_fd_payload(state.encode(sequence=4)),
            )
        )
        snapshot = service.tick(now=10.1)
        assert snapshot.mcu_link_ok is True
        assert snapshot.last_safety_state == state

        proposal = ActionProposal(
            proposal_id=7,
            actions=Action.BUZZER | Action.RED_LIGHT,
            risk_permille=850,
            required_state_mask=1 << SafetyMode.ALARM,
            ttl_100ms=5,
            evidence=Evidence.VISION | Evidence.THERMAL,
            model_version=0x0001_0000,
        )
        service.send_action_proposal(proposal, now=10.2)
        proposal_message = mcu_bus.recv(timeout=0.2)
        assert proposal_message is not None
        assert (
            ActionProposal.decode(
                trim_protocol_payload("ACTION_PROPOSAL", bytes(proposal_message.data))
            )
            == proposal
        )

        result = ActionResult(
            proposal_id=7,
            accepted_actions=Action.BUZZER | Action.RED_LIGHT,
            reject_reason=RejectReason.ACCEPTED,
            resulting_state=SafetyMode.ALARM,
        )
        mcu_bus.send(
            can.Message(
                arbitration_id=CAN_IDS["ACTION_RESULT"],
                is_extended_id=False,
                is_fd=True,
                bitrate_switch=True,
                data=pad_can_fd_payload(result.encode(sequence=5)),
            )
        )
        snapshot = service.tick(now=10.3)
        assert snapshot.pending_proposals == ()
        assert snapshot.recent_results[-1] == result
    finally:
        service.close()
        mcu_bus.shutdown()
