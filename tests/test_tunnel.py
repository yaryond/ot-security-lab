"""Unit tests for the PLC control logic (no Modbus, no network)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plc"))

from tunnel import CO_MAX_PPM, TunnelState, step


def settle(state: TunnelState, seconds: int = 400) -> TunnelState:
    for _ in range(seconds):
        step(state, dt=1.0)
    return state


def test_co_rises_without_fans():
    state = TunnelState(co_ppm=20.0, auto_mode=False)
    step(state, dt=1.0)
    assert state.co_ppm > 20.0


def test_auto_mode_starts_fans_and_recovers():
    state = TunnelState(co_ppm=20.0, auto_mode=True, co_limit_ppm=100)
    settle(state, 600)
    # With fans available, CO must be held below the limit at equilibrium.
    assert state.co_ppm < state.co_limit_ppm
    assert state.alarm is False


def test_fans_engage_before_the_limit():
    state = TunnelState(co_ppm=85.0, auto_mode=True, co_limit_ppm=100)
    step(state, dt=1.0)
    assert state.fan_1 and state.fan_2


def test_hysteresis_keeps_fans_off_when_clean():
    state = TunnelState(co_ppm=30.0, fan_1=True, fan_2=True, auto_mode=True, co_limit_ppm=100)
    step(state, dt=1.0)
    assert not state.fan_1 and not state.fan_2


def test_manual_mode_does_not_autostart_fans():
    state = TunnelState(co_ppm=200.0, auto_mode=False, co_limit_ppm=100)
    step(state, dt=1.0)
    assert not state.fan_1 and not state.fan_2
    assert state.alarm is True  # alarm still reports the true condition


def test_co_is_clamped():
    state = TunnelState(co_ppm=CO_MAX_PPM, auto_mode=False)
    for _ in range(50):
        step(state, dt=1.0)
    assert state.co_ppm <= CO_MAX_PPM


def test_two_fans_clear_faster_than_one():
    one = TunnelState(co_ppm=500.0, fan_1=True, auto_mode=False)
    two = TunnelState(co_ppm=500.0, fan_1=True, fan_2=True, auto_mode=False)
    for _ in range(30):
        step(one, dt=1.0)
        step(two, dt=1.0)
    assert two.co_ppm < one.co_ppm
