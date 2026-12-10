"""Physics and control logic of a simulated road-tunnel ventilation PLC.

Kept free of any Modbus code so it can be unit-tested on its own.

Model
-----
Traffic emits CO at a constant rate. Each running jet fan removes a share of
the CO per second, and some CO always leaks out through the portals.

    dCO/dt = EMISSION - (LEAK + FAN_REMOVAL * fans_on) * CO

Equilibrium: no fans ~= 800 ppm, one fan ~= 89 ppm, two fans ~= 47 ppm.

In AUTO mode the PLC starts both fans above 80 % of the CO limit and stops
them below 40 % (hysteresis). The alarm is raised above the limit.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

EMISSION_PPM_PER_S = 4.0
LEAK_RATE = 0.005
FAN_REMOVAL_RATE = 0.04
CO_MAX_PPM = 1000.0

FAN_ON_RATIO = 0.8
FAN_OFF_RATIO = 0.4


@dataclass
class TunnelState:
    co_ppm: float = 20.0
    fan_1: bool = False
    fan_2: bool = False
    auto_mode: bool = True
    alarm: bool = False
    co_limit_ppm: int = 100

    @property
    def fans_on(self) -> int:
        return int(self.fan_1) + int(self.fan_2)


def step(state: TunnelState, dt: float = 1.0, noise: float = 0.0) -> TunnelState:
    """Advance the simulation by ``dt`` seconds and run one PLC scan."""
    removal = (LEAK_RATE + FAN_REMOVAL_RATE * state.fans_on) * state.co_ppm
    delta = (EMISSION_PPM_PER_S - removal) * dt
    if noise:
        delta += random.uniform(-noise, noise)
    state.co_ppm = min(max(state.co_ppm + delta, 0.0), CO_MAX_PPM)

    if state.auto_mode:
        if state.co_ppm > state.co_limit_ppm * FAN_ON_RATIO:
            state.fan_1 = state.fan_2 = True
        elif state.co_ppm < state.co_limit_ppm * FAN_OFF_RATIO:
            state.fan_1 = state.fan_2 = False

    state.alarm = state.co_ppm > state.co_limit_ppm
    return state
