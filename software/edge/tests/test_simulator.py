from sentinel_x.simulator import run_scenario


def states(scenario: str) -> set[str]:
    return {str(item["state"]) for item in run_scenario(scenario)}


def test_real_fire_reaches_alarm() -> None:
    assert "ALARM" in states("real_fire")


def test_screen_flame_does_not_reach_alarm() -> None:
    assert "ALARM" not in states("screen_flame")
    assert "EMERGENCY" not in states("screen_flame")


def test_link_loss_reaches_degraded() -> None:
    assert "DEGRADED" in states("ai_link_loss")
