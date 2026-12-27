from __future__ import annotations

from sentinel_x.domain import ControlInputs, EvidenceVector, RuntimeResult
from sentinel_x.fusion import RiskFusion
from sentinel_x.state_machine import SafetyStateMachine


class SentinelRuntime:
    def __init__(self) -> None:
        self.fusion = RiskFusion()
        self.state_machine = SafetyStateMachine()

    def reset(self) -> None:
        self.fusion.reset()
        self.state_machine.reset()

    def process(
        self, evidence: EvidenceVector, controls: ControlInputs | None = None
    ) -> RuntimeResult:
        controls = controls or ControlInputs()
        fusion = self.fusion.evaluate(evidence)
        decision = self.state_machine.update(fusion.smoothed_risk, controls)
        return RuntimeResult(fusion=fusion, decision=decision)
