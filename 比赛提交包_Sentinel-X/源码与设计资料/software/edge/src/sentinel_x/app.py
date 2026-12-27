from dataclasses import asdict
from threading import Lock

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

from sentinel_x import __version__
from sentinel_x.config import settings
from sentinel_x.domain import ControlInputs, EvidenceVector
from sentinel_x.runtime import SentinelRuntime
from sentinel_x.simulator import available_scenarios, run_scenario


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidenceRequest(StrictModel):
    vision_flame: float = 0.0
    thermal_anomaly: float = 0.0
    smoke_trend: float = 0.0
    gas_trend: float = 0.0
    audio_anomaly: float = 0.0
    vision_quality: float = 1.0
    thermal_quality: float = 1.0
    environment_quality: float = 1.0
    audio_quality: float = 1.0
    spatial_consistency: float = 0.0
    temporal_consistency: float = 0.0
    manual_alarm: bool = False


class ControlRequest(StrictModel):
    self_test_complete: bool = True
    ai_link_ok: bool = True
    hardware_fault: bool = False
    local_high_risk: bool = False
    acknowledge: bool = False
    reset: bool = False


class EvaluateRequest(StrictModel):
    evidence: EvidenceRequest
    controls: ControlRequest = ControlRequest()


def create_app() -> FastAPI:
    app = FastAPI(title="Sentinel-X Edge API", version=__version__)
    runtime = SentinelRuntime()
    runtime_lock = Lock()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "device_id": settings.device_id,
            "environment": settings.environment,
            "version": __version__,
        }

    @app.get("/v1/system")
    def system_state() -> dict[str, str | int]:
        return {
            "device_id": settings.device_id,
            "can_interface": settings.can_interface,
            "can_channel": settings.can_channel,
            "api_port": settings.api_port,
        }

    @app.get("/v1/scenarios")
    def scenarios() -> dict[str, tuple[str, ...]]:
        return {"scenarios": available_scenarios()}

    @app.post("/v1/simulation/{scenario}")
    def simulation(scenario: str) -> dict[str, object]:
        if scenario not in available_scenarios():
            raise HTTPException(status_code=404, detail="unknown scenario")
        timeline = run_scenario(scenario)
        return {"scenario": scenario, "timeline": timeline}

    @app.post("/v1/risk/evaluate")
    def evaluate(request: EvaluateRequest) -> dict[str, object]:
        try:
            evidence = EvidenceVector(**request.evidence.model_dump())
            controls = ControlInputs(**request.controls.model_dump())
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        with runtime_lock:
            result = runtime.process(evidence, controls)
        return {
            "fusion": asdict(result.fusion),
            "decision": {
                "previous": result.decision.previous.name,
                "current": result.decision.current.name,
                "actions": int(result.decision.actions),
                "reason": result.decision.reason,
            },
        }

    @app.post("/v1/runtime/reset")
    def reset_runtime() -> dict[str, str]:
        with runtime_lock:
            runtime.reset()
        return {"status": "reset"}

    return app


app = create_app()
