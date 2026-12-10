#!/bin/sh
# Router/firewall between the IT zone (10.10.3.0/24) and the OT zone (10.10.1-2.0/24).
#
# MODE=segmented : enforce the trust boundary (default-deny, only HMI->PLC:502)
# MODE=flat      : route everything (simulates a classic unsegmented site)
#
# Both modes forward packets, so the "before/after" demo is a single env var.
set -eu

MODE="${MODE:-segmented}"
PLC="${PLC_IP:-10.10.1.10}"
HMI="${HMI_IP:-10.10.2.10}"

echo "[fw] starting in MODE=${MODE}"

sysctl -w net.ipv4.ip_forward=1 >/dev/null

iptables -F
iptables -t nat -F
iptables -P FORWARD DROP

if [ "$MODE" = "flat" ]; then
    echo "[fw] FLAT: forwarding all traffic between zones (no segmentation)"
    iptables -P FORWARD ACCEPT
else
    echo "[fw] SEGMENTED: default-deny; only ${HMI} -> ${PLC}:502 permitted"
    # Allow established/related return traffic.
    iptables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT
    # The one sanctioned OT flow: HMI polling the PLC over Modbus.
    iptables -A FORWARD -s "$HMI" -d "$PLC" -p tcp --dport 502 -j ACCEPT
    # Everything else crossing the firewall is logged and dropped.
    iptables -A FORWARD -j LOG --log-prefix "FW-DROP " --log-level 4
    iptables -A FORWARD -j DROP
fi

echo "[fw] rules installed:"
iptables -S FORWARD

# Keep the container alive as the zones' gateway.
tail -f /dev/null
