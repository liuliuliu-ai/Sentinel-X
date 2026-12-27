from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum, IntFlag

from sentinel_x.generated_protocol import (
    CAN_IDS,
    PROTOCOL_VERSION,
    decode_message,
    encode_message,
)


class SafetyMode(IntEnum):
    SELF_TEST = 0
    NORMAL = 1
    SUSPECT = 2
    ALARM = 3
    EMERGENCY = 4
    RECOVERY = 5
    DEGRADED = 6
    FAULT = 7


class Evidence(IntFlag):
    NONE = 0
    VISION = 1 << 0
    THERMAL = 1 << 1
    ENVIRONMENT = 1 << 2
    AUDIO = 1 << 3
    MANUAL = 1 << 4


class Action(IntFlag):
    NONE = 0
    BUZZER = 1 << 0
    RED_LIGHT = 1 << 1
    FAN = 1 << 2
    PUMP = 1 << 3
    ACTIVE_SCAN = 1 << 4


class RejectReason(IntEnum):
    ACCEPTED = 0
    PROTOCOL = 1
    STALE = 2
    AI_LINK = 3
    STATE = 4
    INTERLOCK = 5
    ACTUATOR_FAULT = 6
    UNSUPPORTED_ACTION = 7
    DUPLICATE = 8
    RISK_RANGE = 9


@dataclass(frozen=True, slots=True)
class FrameHeader:
    version: int
    sequence: int
    flags: int = 0

    def encode(self) -> bytes:
        for name, value in (
            ("version", self.version),
            ("sequence", self.sequence),
            ("flags", self.flags),
        ):
            if not 0 <= value <= 0xFF:
                raise ValueError(f"{name} must fit in uint8")
        return bytes((self.version, self.sequence, self.flags))

    @classmethod
    def decode(cls, raw: bytes) -> FrameHeader:
        if len(raw) < 3:
            raise ValueError("frame is shorter than the protocol header")
        return cls(*raw[:3])


@dataclass(frozen=True, slots=True)
class SafetyState:
    mode: SafetyMode
    capability_level: int
    interlock_bits: int
    output_bits: int
    local_risk_permille: int
    uptime_100ms: int

    def encode(self, sequence: int, flags: int = 0) -> bytes:
        if not 0 <= self.capability_level <= 3:
            raise ValueError("capability_level must be in range 0..3")
        if not 0 <= self.local_risk_permille <= 1000:
            raise ValueError("local_risk_permille must be in range 0..1000")
        return encode_message(
            "SAFETY_STATE",
            sequence,
            flags,
            state=int(self.mode),
            capability_level=self.capability_level,
            interlock_bits=self.interlock_bits,
            output_bits=self.output_bits,
            local_risk_permille=self.local_risk_permille,
            uptime_100ms=self.uptime_100ms,
        )

    @classmethod
    def decode(cls, raw: bytes) -> SafetyState:
        _, _, values = decode_message("SAFETY_STATE", raw)
        return cls(
            mode=SafetyMode(values["state"]),
            capability_level=values["capability_level"],
            interlock_bits=values["interlock_bits"],
            output_bits=values["output_bits"],
            local_risk_permille=values["local_risk_permille"],
            uptime_100ms=values["uptime_100ms"],
        )


@dataclass(frozen=True, slots=True)
class AIHeartbeat:
    mode: int
    health_bits: int
    uptime_100ms: int
    model_version: int

    def encode(self, sequence: int, flags: int = 0) -> bytes:
        return encode_message(
            "AI_HEARTBEAT",
            sequence,
            flags,
            mode=self.mode,
            health_bits=self.health_bits,
            uptime_100ms=self.uptime_100ms,
            model_version=self.model_version,
        )

    @classmethod
    def decode(cls, raw: bytes) -> AIHeartbeat:
        _, _, values = decode_message("AI_HEARTBEAT", raw)
        return cls(
            mode=values["mode"],
            health_bits=values["health_bits"],
            uptime_100ms=values["uptime_100ms"],
            model_version=values["model_version"],
        )


@dataclass(frozen=True, slots=True)
class ActionProposal:
    proposal_id: int
    actions: Action
    risk_permille: int
    required_state_mask: int
    ttl_100ms: int
    evidence: Evidence
    model_version: int

    def encode(self, sequence: int, flags: int = 0) -> bytes:
        if not 0 <= self.risk_permille <= 1000:
            raise ValueError("risk_permille must be in range 0..1000")
        if self.actions == Action.NONE:
            raise ValueError("actions must not be empty")
        if self.required_state_mask == 0:
            raise ValueError("required_state_mask must not be empty")
        if not 1 <= self.ttl_100ms <= 50:
            raise ValueError("ttl_100ms must be in range 1..50")
        return encode_message(
            "ACTION_PROPOSAL",
            sequence,
            flags,
            proposal_id=self.proposal_id,
            action_bits=int(self.actions),
            risk_ai_permille=self.risk_permille,
            required_state_mask=self.required_state_mask,
            ttl_100ms=self.ttl_100ms,
            evidence_mask=int(self.evidence),
            model_version=self.model_version,
        )

    @classmethod
    def decode(cls, raw: bytes) -> ActionProposal:
        _, _, values = decode_message("ACTION_PROPOSAL", raw)
        return cls(
            proposal_id=values["proposal_id"],
            actions=Action(values["action_bits"]),
            risk_permille=values["risk_ai_permille"],
            required_state_mask=values["required_state_mask"],
            ttl_100ms=values["ttl_100ms"],
            evidence=Evidence(values["evidence_mask"]),
            model_version=values["model_version"],
        )


@dataclass(frozen=True, slots=True)
class ActionResult:
    proposal_id: int
    accepted_actions: Action
    reject_reason: RejectReason
    resulting_state: SafetyMode

    def encode(self, sequence: int, flags: int = 0) -> bytes:
        return encode_message(
            "ACTION_RESULT",
            sequence,
            flags,
            proposal_id=self.proposal_id,
            accepted_action_bits=int(self.accepted_actions),
            reject_reason=int(self.reject_reason),
            resulting_state=int(self.resulting_state),
        )

    @classmethod
    def decode(cls, raw: bytes) -> ActionResult:
        _, _, values = decode_message("ACTION_RESULT", raw)
        return cls(
            proposal_id=values["proposal_id"],
            accepted_actions=Action(values["accepted_action_bits"]),
            reject_reason=RejectReason(values["reject_reason"]),
            resulting_state=SafetyMode(values["resulting_state"]),
        )


@dataclass(frozen=True, slots=True)
class ThermalFeature:
    max_temp_centi: int
    ambient_centi: int
    rise_centi_per_s: int
    hot_area_permille: int
    centroid_x: int
    centroid_y: int
    quality: int
    sensor_status: int = 0

    def encode(self, sequence: int, flags: int = 0) -> bytes:
        if not 0 <= self.quality <= 100:
            raise ValueError("quality must be in range 0..100")
        return encode_message(
            "THERMAL_FEATURE",
            sequence,
            flags,
            max_temp_centi=self.max_temp_centi,
            ambient_centi=self.ambient_centi,
            rise_centi_per_s=self.rise_centi_per_s,
            hot_area_permille=self.hot_area_permille,
            centroid_x=self.centroid_x,
            centroid_y=self.centroid_y,
            quality=self.quality,
            sensor_status=self.sensor_status,
        )


__all__ = [
    "CAN_IDS",
    "PROTOCOL_VERSION",
    "AIHeartbeat",
    "Action",
    "ActionProposal",
    "ActionResult",
    "Evidence",
    "FrameHeader",
    "RejectReason",
    "SafetyMode",
    "SafetyState",
    "ThermalFeature",
]
