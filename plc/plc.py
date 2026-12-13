"""Modbus/TCP server that exposes the tunnel ventilation PLC.

Register map (zero-based):

    Coils              0 fan_1        1 fan_2        2 auto_mode    3 alarm (read-only by convention)
    Holding registers  0 co_ppm       1 co_limit_ppm

Like most real PLCs, Modbus has no authentication: anyone who can reach
TCP/502 can read and write these values. Protecting it is the network's job.
"""

from __future__ import annotations

import asyncio
import logging
import os

from pymodbus.datastore import (
    ModbusSequentialDataBlock,
    ModbusServerContext,
    ModbusSlaveContext,
)
from pymodbus.device import ModbusDeviceIdentification
from pymodbus.server import StartAsyncTcpServer
from tunnel import TunnelState, step

COILS, HOLDING = 1, 3  # pymodbus function-code groups for getValues/setValues
C_FAN_1, C_FAN_2, C_AUTO, C_ALARM = 0, 1, 2, 3
HR_CO, HR_LIMIT = 0, 1

log = logging.getLogger("plc")


def build_context(state: TunnelState) -> ModbusServerContext:
    slave = ModbusSlaveContext(
        co=ModbusSequentialDataBlock(0, [0] * 16),
        hr=ModbusSequentialDataBlock(0, [0] * 16),
        di=ModbusSequentialDataBlock(0, [0] * 16),
        ir=ModbusSequentialDataBlock(0, [0] * 16),
    )
    context = ModbusServerContext(slaves=slave, single=True)
    publish(context, state)
    return context


def publish(context: ModbusServerContext, state: TunnelState) -> None:
    """Write the PLC state into the Modbus data blocks."""
    dev = context[0]
    dev.setValues(COILS, 0, [state.fan_1, state.fan_2, state.auto_mode, state.alarm])
    dev.setValues(HOLDING, 0, [round(state.co_ppm), state.co_limit_ppm])


def absorb(context: ModbusServerContext, state: TunnelState) -> None:
    """Pick up values that a Modbus client wrote since the last scan."""
    dev = context[0]
    fan_1, fan_2, auto = dev.getValues(COILS, 0, 3)
    limit = dev.getValues(HOLDING, HR_LIMIT, 1)[0]
    changes = []
    for name, old, new in (
        ("fan_1", state.fan_1, bool(fan_1)),
        ("fan_2", state.fan_2, bool(fan_2)),
        ("auto_mode", state.auto_mode, bool(auto)),
        ("co_limit_ppm", state.co_limit_ppm, int(limit)),
    ):
        if old != new:
            changes.append(f"{name}: {old} -> {new}")
            setattr(state, name, new)
    if changes:
        log.warning("external write: %s", ", ".join(changes))


async def scan_loop(context: ModbusServerContext, state: TunnelState, period: float) -> None:
    last_alarm = state.alarm
    while True:
        absorb(context, state)
        step(state, dt=period, noise=0.5)
        publish(context, state)
        if state.alarm != last_alarm:
            log.warning("ALARM %s (CO %.0f ppm)", "RAISED" if state.alarm else "cleared", state.co_ppm)
            last_alarm = state.alarm
        await asyncio.sleep(period)


def identity() -> ModbusDeviceIdentification:
    ident = ModbusDeviceIdentification()
    ident.VendorName = "OT-LAB"
    ident.ProductCode = "TV-PLC"
    ident.ProductName = "Tunnel Ventilation PLC (simulated)"
    ident.ModelName = "TV-1000"
    ident.MajorMinorRevision = "1.0"
    return ident


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    host = os.getenv("PLC_HOST", "0.0.0.0")
    port = int(os.getenv("PLC_PORT", "502"))
    period = float(os.getenv("SCAN_PERIOD_S", "1.0"))

    state = TunnelState()
    context = build_context(state)
    asyncio.create_task(scan_loop(context, state, period))
    log.info("tunnel ventilation PLC listening on %s:%s", host, port)
    await StartAsyncTcpServer(context=context, identity=identity(), address=(host, port))


if __name__ == "__main__":
    asyncio.run(main())
