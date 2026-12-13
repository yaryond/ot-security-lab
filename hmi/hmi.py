"""Read-only HMI: polls the PLC over Modbus and exposes Prometheus metrics.

This is the only host that is allowed to talk to the PLC in segmented mode.
"""

from __future__ import annotations

import logging
import os
import time

from prometheus_client import Gauge, start_http_server
from pymodbus.client import ModbusTcpClient

PLC_HOST = os.getenv("PLC_HOST", "10.10.1.10")
PLC_PORT = int(os.getenv("PLC_PORT", "502"))
POLL_S = float(os.getenv("POLL_PERIOD_S", "2"))
METRICS_PORT = int(os.getenv("METRICS_PORT", "9100"))

PLC_UP = Gauge("plc_up", "1 if the last Modbus poll succeeded")
CO = Gauge("tunnel_co_ppm", "CO concentration in the tunnel (ppm)")
CO_LIMIT = Gauge("tunnel_co_limit_ppm", "Configured CO alarm limit (ppm)")
FAN = Gauge("tunnel_fan_on", "1 if the jet fan is running", ["fan"])
AUTO = Gauge("tunnel_auto_mode", "1 if the PLC is in automatic mode")
ALARM = Gauge("tunnel_alarm", "1 if the CO alarm is active")

log = logging.getLogger("hmi")


def poll(client: ModbusTcpClient) -> bool:
    coils = client.read_coils(0, 4, slave=1)
    regs = client.read_holding_registers(0, 2, slave=1)
    if coils.isError() or regs.isError():
        return False
    fan_1, fan_2, auto, alarm = coils.bits[:4]
    co, limit = regs.registers
    CO.set(co)
    CO_LIMIT.set(limit)
    FAN.labels("1").set(int(fan_1))
    FAN.labels("2").set(int(fan_2))
    AUTO.set(int(auto))
    ALARM.set(int(alarm))
    log.info("CO=%4d ppm  fans=%d%d  auto=%d  alarm=%d", co, fan_1, fan_2, auto, alarm)
    return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    start_http_server(METRICS_PORT)
    client = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
    while True:
        try:
            ok = client.connect() and poll(client)
        except Exception as exc:  # noqa: BLE001 - keep polling whatever happens
            log.warning("poll failed: %s", exc)
            ok = False
        PLC_UP.set(int(ok))
        time.sleep(POLL_S)


if __name__ == "__main__":
    main()
