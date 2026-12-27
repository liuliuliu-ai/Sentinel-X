from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from time import monotonic
from typing import Final

import can

from sentinel_x.generated_protocol import CAN_IDS, MESSAGE_SPECS
from sentinel_x.protocol import ActionProposal, ActionResult, AIHeartbeat, SafetyState

CAN_FD_LENGTHS: Final[tuple[int, ...]] = (0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 16, 20, 24, 32, 48, 64)
MCU_TO_AI_NAMES: Final[dict[int, str]] = {
    spec.can_id: name for name, spec in MESSAGE_SPECS.items() if spec.direction == "mcu_to_ai"
}


def pad_can_fd_payload(payload: bytes) -> bytes:
    for length in CAN_FD_LENGTHS:
        if length >= len(payload):
            return payload.ljust(length, b"\x00")
    raise ValueError("CAN-FD payload exceeds 64 bytes")


def trim_protocol_payload(name: str, payload: bytes) -> bytes:
    expected = MESSAGE_SPECS[name].frame_size
    if len(payload) < expected:
        raise ValueError(f"{name} transport payload is shorter than {expected} bytes")
    return payload[:expected]


@dataclass(frozen=True, slots=True)
class CanSnapshot:
    mcu_link_ok: bool
    last_safety_state: SafetyState | None
    pending_proposals: tuple[int, ...]
    recent_results: tuple[ActionResult, ...]
    rx_errors: int


class CanService:
    def __init__(
        self,
        bus: can.BusABC,
        *,
        model_version: int = 0x0001_0000,
        heartbeat_period_s: float = 0.2,
        link_timeout_s: float = 0.6,
    ) -> None:
        self._bus = bus
        self._model_version = model_version
        self._heartbeat_period_s = heartbeat_period_s
        self._link_timeout_s = link_timeout_s
        self._sequence = 0
        self._started_at = monotonic()
        self._last_heartbeat_at: float | None = None
        self._last_safety_at: float | None = None
        self._last_safety_state: SafetyState | None = None
        self._pending: dict[int, float] = {}
        self._results: deque[ActionResult] = deque(maxlen=32)
        self._rx_errors = 0

    @classmethod
    def open(
        cls,
        *,
        interface: str,
        channel: str,
        model_version: int = 0x0001_0000,
    ) -> CanService:
        bus = can.Bus(
            interface=interface,
            channel=channel,
            receive_own_messages=False,
            fd=True,
        )
        return cls(bus, model_version=model_version)

    def close(self) -> None:
        self._bus.shutdown()

    def _next_sequence(self) -> int:
        value = self._sequence
        self._sequence = (self._sequence + 1) & 0xFF
        return value

    def _send(self, name: str, payload: bytes) -> None:
        self._bus.send(
            can.Message(
                arbitration_id=CAN_IDS[name],
                is_extended_id=False,
                is_fd=True,
                bitrate_switch=True,
                data=pad_can_fd_payload(payload),
            )
        )

    def send_heartbeat(self, now: float | None = None) -> None:
        now = monotonic() if now is None else now
        heartbeat = AIHeartbeat(
            mode=1,
            health_bits=0,
            uptime_100ms=max(0, int((now - self._started_at) * 10)),
            model_version=self._model_version,
        )
        self._send("AI_HEARTBEAT", heartbeat.encode(self._next_sequence()))
        self._last_heartbeat_at = now

    def send_action_proposal(self, proposal: ActionProposal, now: float | None = None) -> None:
        now = monotonic() if now is None else now
        self._send("ACTION_PROPOSAL", proposal.encode(self._next_sequence()))
        self._pending[proposal.proposal_id] = now + proposal.ttl_100ms / 10.0

    def tick(self, now: float | None = None, *, receive_limit: int = 32) -> CanSnapshot:
        now = monotonic() if now is None else now
        if (
            self._last_heartbeat_at is None
            or now - self._last_heartbeat_at >= self._heartbeat_period_s
        ):
            self.send_heartbeat(now)

        for _ in range(receive_limit):
            message = self._bus.recv(timeout=0.0)
            if message is None:
                break
            name = MCU_TO_AI_NAMES.get(message.arbitration_id)
            if name is None:
                continue
            try:
                raw = trim_protocol_payload(name, bytes(message.data))
                if name == "SAFETY_STATE":
                    self._last_safety_state = SafetyState.decode(raw)
                    self._last_safety_at = now
                elif name == "ACTION_RESULT":
                    result = ActionResult.decode(raw)
                    self._results.append(result)
                    self._pending.pop(result.proposal_id, None)
            except (ValueError, KeyError):
                self._rx_errors += 1

        self._pending = {
            proposal_id: deadline
            for proposal_id, deadline in self._pending.items()
            if deadline >= now
        }
        return self.snapshot(now)

    def snapshot(self, now: float | None = None) -> CanSnapshot:
        now = monotonic() if now is None else now
        link_ok = (
            self._last_safety_at is not None and now - self._last_safety_at <= self._link_timeout_s
        )
        return CanSnapshot(
            mcu_link_ok=link_ok,
            last_safety_state=self._last_safety_state,
            pending_proposals=tuple(sorted(self._pending)),
            recent_results=tuple(self._results),
            rx_errors=self._rx_errors,
        )
