# OT Security Lab — segmenting and monitoring a Modbus PLC

A self-contained lab that shows **why OT network segmentation matters** and how
to detect when it is missing. A simulated road-tunnel ventilation PLC speaks
Modbus/TCP; an HMI polls it; a routing firewall sits between the IT and OT
zones; and Suricata watches the wire. Flip one environment variable to switch
between a flat network and a segmented one and watch the difference, both in the
firewall logs and in the IDS alerts.

Everything runs in Docker with `make up`. Nothing here touches real hardware or
a real plant — the PLC is a Python simulation of a safety process, built to make
the **defensive** controls observable.

> Why this project: I spent time on tunnel SCADA systems (Siemens S7, PROFINET,
> OT/IT separation) and wanted a reproducible way to demonstrate the network
> controls that keep that kind of process safe.

## Architecture

```mermaid
flowchart LR
    subgraph IT["IT zone — 10.10.3.0/24"]
        A["Untrusted host\n(reachability probe)"]
    end
    subgraph OTH["HMI zone — 10.10.2.0/24"]
        H["HMI\nread-only poller\nexports metrics"]
    end
    subgraph OTP["OT zone — 10.10.1.0/24"]
        P["PLC\nModbus/TCP :502\ntunnel ventilation"]
    end
    subgraph MON["Monitoring — 10.10.4.0/24"]
        PR["Prometheus"] --> GR["Grafana"]
    end
    A -. blocked in segmented mode .-> FW
    H -->|"allowed: HMI → PLC:502"| FW["Firewall / router\n+ Suricata IDS"]
    FW --> P
    H --> PR
```

The firewall is the only path between zones. Suricata shares the firewall's
network namespace, so it inspects every packet that crosses the boundary.

## The demo

```bash
cp .env.example .env
make up                 # build + start everything
make logs               # watch the HMI poll the PLC and the fans cycle
```

Open Grafana at <http://localhost:3000> (anonymous viewer is on) and watch CO,
the jet fans and the alarm. Then run the reachability probe from the untrusted
IT host:

```bash
make probe
```

**Segmented mode (default):** the probe is dropped at the firewall.

```
[probe] BLOCKED - TCP connection refused or timed out.
[probe] network segmentation is doing its job: the PLC is not reachable from here.
```

**Flat mode:** drop the segmentation and try again.

```bash
make flat
make probe              # now the untrusted host reaches the PLC
make alerts             # Suricata flagged it anyway
make segmented          # restore the boundary
```

In flat mode the probe reaches TCP/502 and can read the controller — exactly the
exposure an unsegmented site has. Either way, Suricata raises an alert, because
only the HMI's IP is allowed to speak Modbus to the PLC:

```
OT LAB TCP connection attempt to PLC port from unauthorized source
OT LAB Modbus to PLC from unauthorized source
```

So the lab shows the two controls working together: **segmentation prevents**
the access, **monitoring detects** the attempt even when prevention is missing.

## What's inside

| Path | What it is |
|---|---|
| `plc/` | Modbus/TCP server simulating the tunnel. `tunnel.py` is the physics + control logic (unit-tested); `plc.py` is the server and register map. |
| `hmi/` | Read-only poller that turns PLC registers into Prometheus metrics. |
| `firewall/` | Alpine + iptables router; `MODE` selects segmented or flat. |
| `suricata/` | IDS config and Modbus rules for the trust boundary. |
| `attacker/` | Unauthorized-reachability **probe** — a connectivity check, not an exploit. It never writes to the PLC or changes the process. |
| `monitoring/` | Prometheus scrape config + provisioned Grafana dashboard. |
| `tests/` | Pytest suite for the control logic. |
| `.github/workflows/ci.yml` | Lint, unit tests, `docker compose build`, and a Suricata rule check. |

### Register map

| Modbus object | Address | Meaning |
|---|---|---|
| Coil | 0 / 1 | jet fan 1 / fan 2 |
| Coil | 2 | automatic mode |
| Coil | 3 | alarm |
| Holding register | 0 | CO concentration (ppm) |
| Holding register | 1 | CO alarm limit (ppm) |

Modbus has no authentication — any host that reaches TCP/502 can read and write
these. That is the whole point: the controller cannot defend itself, so the
network has to. Writes from outside are logged by the PLC as `external write`.

## Running the checks locally

```bash
make test     # control-logic unit tests
make lint     # ruff
```

## Notes and next steps

- The PLC is a simulation; the model is deliberately simple (see `plc/tunnel.py`).
- Suricata here uses custom rules plus its built-in Modbus parser; a production
  setup would add the ET/OPEN OT ruleset and ship `eve.json` to a SIEM.
- Possible extensions: per-flow rate limiting, a Grafana panel fed by Suricata
  alerts, and a second PLC to show east-west segmentation inside the OT zone.

## License

MIT — see [LICENSE](LICENSE).
