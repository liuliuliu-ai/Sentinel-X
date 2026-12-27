from __future__ import annotations

from sentinel_x.domain import ControlInputs, StateDecision
from sentinel_x.protocol import Action, SafetyMode


class SafetyStateMachine:
    """Hysteretic state machine used by the edge runtime and simulator."""

    def __init__(self) -> None:
        self.mode = SafetyMode.SELF_TEST
        self._high_count = 0
        self._low_count = 0

    def reset(self) -> None:
        self.mode = SafetyMode.SELF_TEST
        self._high_count = 0
        self._low_count = 0

    def update(self, risk: float, controls: ControlInputs) -> StateDecision:
        previous = self.mode
        reason = "state held"

        if controls.hardware_fault:
            self.mode = SafetyMode.FAULT
            reason = "hardware fault asserted"
        elif self.mode is SafetyMode.FAULT:
            if controls.reset and controls.self_test_complete:
                self.mode = SafetyMode.NORMAL
                reason = "fault reset after self-test"
        elif self.mode is SafetyMode.SELF_TEST:
            if controls.self_test_complete:
                self.mode = SafetyMode.NORMAL
                reason = "self-test completed"
        elif not controls.ai_link_ok and self.mode in (SafetyMode.NORMAL, SafetyMode.SUSPECT):
            self.mode = SafetyMode.DEGRADED
            reason = "AI heartbeat lost"
        elif self.mode is SafetyMode.DEGRADED:
            if controls.local_high_risk:
                self.mode = SafetyMode.ALARM
                reason = "MCU local rule raised alarm while degraded"
            elif controls.ai_link_ok:
                self.mode = SafetyMode.NORMAL
                reason = "AI heartbeat restored and state synchronized"
        elif self.mode is SafetyMode.NORMAL:
            if risk >= 0.35:
                self.mode = SafetyMode.SUSPECT
                reason = "risk crossed suspect threshold"
        elif self.mode is SafetyMode.SUSPECT:
            self._update_counters(risk, high_threshold=0.70, low_threshold=0.25)
            if self._high_count >= 2:
                self.mode = SafetyMode.ALARM
                reason = "risk remained above alarm threshold"
                self._clear_counters()
            elif self._low_count >= 3:
                self.mode = SafetyMode.NORMAL
                reason = "risk returned below suspect hysteresis"
                self._clear_counters()
        elif self.mode is SafetyMode.ALARM:
            self._update_counters(risk, high_threshold=0.90, low_threshold=0.45)
            if risk >= 0.90 and self._high_count >= 2:
                self.mode = SafetyMode.EMERGENCY
                reason = "risk remained above emergency threshold"
                self._clear_counters()
            elif controls.acknowledge and self._low_count >= 3:
                self.mode = SafetyMode.RECOVERY
                reason = "alarm acknowledged after risk reduction"
                self._clear_counters()
        elif self.mode is SafetyMode.EMERGENCY:
            self._update_counters(risk, high_threshold=1.1, low_threshold=0.45)
            if controls.acknowledge and self._low_count >= 5:
                self.mode = SafetyMode.RECOVERY
                reason = "emergency acknowledged after sustained safe readings"
                self._clear_counters()
        elif self.mode is SafetyMode.RECOVERY:
            self._update_counters(risk, high_threshold=0.70, low_threshold=0.25)
            if self._high_count >= 1:
                self.mode = SafetyMode.ALARM
                reason = "risk rose again during recovery"
                self._clear_counters()
            elif self._low_count >= 5:
                self.mode = SafetyMode.NORMAL
                reason = "recovery observation window completed"
                self._clear_counters()

        if self.mode is not previous and self.mode not in (
            SafetyMode.SUSPECT,
            SafetyMode.ALARM,
            SafetyMode.EMERGENCY,
            SafetyMode.RECOVERY,
        ):
            self._clear_counters()

        return StateDecision(
            previous=previous,
            current=self.mode,
            actions=self._actions_for(self.mode, controls.local_high_risk),
            reason=reason,
        )

    def _update_counters(self, risk: float, high_threshold: float, low_threshold: float) -> None:
        self._high_count = self._high_count + 1 if risk >= high_threshold else 0
        self._low_count = self._low_count + 1 if risk < low_threshold else 0

    def _clear_counters(self) -> None:
        self._high_count = 0
        self._low_count = 0

    @staticmethod
    def _actions_for(mode: SafetyMode, local_high_risk: bool) -> Action:
        if mode is SafetyMode.NORMAL:
            return Action.NONE
        if mode is SafetyMode.SUSPECT:
            return Action.ACTIVE_SCAN
        if mode is SafetyMode.ALARM:
            return Action.BUZZER | Action.RED_LIGHT | Action.FAN
        if mode is SafetyMode.EMERGENCY:
            return Action.BUZZER | Action.RED_LIGHT | Action.FAN | Action.PUMP
        if mode is SafetyMode.DEGRADED:
            return Action.RED_LIGHT | (Action.BUZZER if local_high_risk else Action.NONE)
        if mode is SafetyMode.FAULT:
            return Action.BUZZER | Action.RED_LIGHT
        return Action.RED_LIGHT
