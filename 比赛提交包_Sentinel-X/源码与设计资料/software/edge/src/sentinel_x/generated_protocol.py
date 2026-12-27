"""Generated from protocol/messages.yaml. Do not edit manually."""

from __future__ import annotations

from dataclasses import dataclass
from struct import Struct
from typing import Final

PROTOCOL_VERSION: Final[int] = 9
HEADER_STRUCT: Final[Struct] = Struct("<BBB")

@dataclass(frozen=True, slots=True)
class MessageSpec:
    can_id: int
    direction: str
    fields: tuple[str, ...]
    payload_struct: Struct

    @property
    def frame_size(self) -> int:
        return HEADER_STRUCT.size + self.payload_struct.size

MESSAGE_SPECS: Final[dict[str, MessageSpec]] = {
    "SAFETY_STATE": MessageSpec(
        can_id=128,
        direction="mcu_to_ai",
        fields=('state', 'capability_level', 'interlock_bits', 'output_bits', 'local_risk_permille', 'uptime_100ms'),
        payload_struct=Struct("<BBHHHI"),
    ),
    "AI_HEARTBEAT": MessageSpec(
        can_id=144,
        direction="ai_to_mcu",
        fields=('mode', 'health_bits', 'uptime_100ms', 'model_version'),
        payload_struct=Struct("<BHII"),
    ),
    "ACTION_PROPOSAL": MessageSpec(
        can_id=256,
        direction="ai_to_mcu",
        fields=('proposal_id', 'action_bits', 'risk_ai_permille', 'required_state_mask', 'ttl_100ms', 'evidence_mask', 'model_version'),
        payload_struct=Struct("<HHHBBHI"),
    ),
    "ACTION_RESULT": MessageSpec(
        can_id=272,
        direction="mcu_to_ai",
        fields=('proposal_id', 'accepted_action_bits', 'reject_reason', 'resulting_state'),
        payload_struct=Struct("<HHBB"),
    ),
    "THERMAL_FEATURE": MessageSpec(
        can_id=384,
        direction="mcu_to_ai",
        fields=('max_temp_centi', 'ambient_centi', 'rise_centi_per_s', 'hot_area_permille', 'centroid_x', 'centroid_y', 'quality', 'sensor_status'),
        payload_struct=Struct("<hhhHHHBB"),
    ),
    "ENV_FEATURE": MessageSpec(
        can_id=400,
        direction="mcu_to_ai",
        fields=('temperature_centi', 'humidity_centi', 'gas_index', 'gas_slope', 'smoke_level', 'quality', 'sensor_status'),
        payload_struct=Struct("<hHHhHBB"),
    ),
    "DEVICE_HEALTH": MessageSpec(
        can_id=416,
        direction="mcu_to_ai",
        fields=('capability_level', 'sensor_health_bits', 'actuator_health_bits', 'supply_mv', 'board_temp_centi'),
        payload_struct=Struct("<BHHHh"),
    ),
    "ACTIVE_SCAN_CMD": MessageSpec(
        can_id=512,
        direction="ai_to_mcu",
        fields=('command_id', 'pan_centi_deg', 'tilt_centi_deg', 'settle_time_ms', 'ttl_100ms'),
        payload_struct=Struct("<HhhHB"),
    ),
    "PTZ_STATUS": MessageSpec(
        can_id=528,
        direction="mcu_to_ai",
        fields=('command_id', 'pan_centi_deg', 'tilt_centi_deg', 'motion_state', 'fault_bits'),
        payload_struct=Struct("<HhhBH"),
    ),
}

CAN_IDS: Final[dict[str, int]] = {
    name: message.can_id for name, message in MESSAGE_SPECS.items()
}

def encode_message(
    name: str, sequence: int, flags: int = 0, **values: int
) -> bytes:
    spec = MESSAGE_SPECS[name]
    if not 0 <= sequence <= 0xFF:
        raise ValueError("sequence must fit in uint8")
    if not 0 <= flags <= 0xFF:
        raise ValueError("flags must fit in uint8")
    missing = [field for field in spec.fields if field not in values]
    extra = sorted(set(values) - set(spec.fields))
    if missing or extra:
        raise ValueError(f"field mismatch: missing={missing}, extra={extra}")
    payload = spec.payload_struct.pack(*(values[field] for field in spec.fields))
    return HEADER_STRUCT.pack(PROTOCOL_VERSION, sequence, flags) + payload

def decode_message(name: str, raw: bytes) -> tuple[int, int, dict[str, int]]:
    spec = MESSAGE_SPECS[name]
    if len(raw) != spec.frame_size:
        raise ValueError(f"{name} frame must be {spec.frame_size} bytes")
    version, sequence, flags = HEADER_STRUCT.unpack_from(raw)
    if version >> 4 != PROTOCOL_VERSION >> 4:
        raise ValueError(f"unsupported protocol major version: {version:#04x}")
    unpacked = spec.payload_struct.unpack_from(raw, HEADER_STRUCT.size)
    return sequence, flags, dict(zip(spec.fields, unpacked, strict=True))
