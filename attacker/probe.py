"""Unauthorized-reachability probe for the OT lab (defensive validation).

This runs from an IT-zone host that has NO business talking to the PLC. It is
a connectivity check, not an attack tool: it opens a TCP connection to the
Modbus port and issues a single read, then reports whether it got through.

Purpose: prove that network controls work.
  * flat mode      -> the probe reaches the PLC   (demonstrates the risk)
  * segmented mode -> the firewall drops it        (demonstrates the control)

In both cases the attempt from an unexpected source IP is exactly what the
Suricata rules in ../suricata/rules/ are written to flag. The probe never
writes to the PLC and never changes the process.
"""

from __future__ import annotations

import os
import socket
import sys

from pymodbus.client import ModbusTcpClient

TARGET = os.getenv("PLC_HOST", "10.10.1.10")
PORT = int(os.getenv("PLC_PORT", "502"))
TIMEOUT = float(os.getenv("PROBE_TIMEOUT_S", "4"))


def tcp_open() -> bool:
    try:
        with socket.create_connection((TARGET, PORT), timeout=TIMEOUT):
            return True
    except OSError:
        return False


def main() -> int:
    print(f"[probe] checking whether {TARGET}:{PORT} is reachable from this zone")
    if not tcp_open():
        print("[probe] BLOCKED - TCP connection refused or timed out.")
        print("[probe] network segmentation is doing its job: the PLC is not reachable from here.")
        return 1

    print("[probe] TCP port is OPEN from an untrusted host - this is a finding.")
    client = ModbusTcpClient(TARGET, port=PORT, timeout=TIMEOUT)
    client.connect()
    rr = client.read_holding_registers(0, 1, slave=1)
    client.close()
    if not rr.isError():
        print(f"[probe] Modbus read succeeded (CO={rr.registers[0]} ppm).")
        print("[probe] an unauthorized host can read the controller. In segmented mode this must be blocked.")
    print("[probe] expect a Suricata alert for Modbus traffic from an unauthorized source.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
