from sentinel_x.domain import ControlInputs
from sentinel_x.protocol import Action, SafetyMode
from sentinel_x.state_machine import SafetyStateMachine


def test_alarm_requires_sustained_high_risk() -> None:
    machine = SafetyStateMachine()
    machine.update(0.0, ControlInputs())
    assert machine.update(0.4, ControlInputs()).current is SafetyMode.SUSPECT
    assert machine.update(0.8, ControlInputs()).current is SafetyMode.SUSPECT
    decision = machine.update(0.8, ControlInputs())

    assert decision.current is SafetyMode.ALARM
    assert decision.actions & Action.BUZZER
    assert decision.actions & Action.FAN


def test_ai_link_loss_enters_degraded_without_pump() -> None:
    machine = SafetyStateMachine()
    machine.update(0.0, ControlInputs())
    decision = machine.update(0.1, ControlInputs(ai_link_ok=False))

    assert decision.current is SafetyMode.DEGRADED
    assert not decision.actions & Action.PUMP


def test_hardware_fault_has_priority() -> None:
    machine = SafetyStateMachine()
    decision = machine.update(0.0, ControlInputs(hardware_fault=True))

    assert decision.current is SafetyMode.FAULT
    assert decision.actions == Action.BUZZER | Action.RED_LIGHT
