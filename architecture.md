# Architecture

All addresses below are examples (`192.168.10.0/24` LAN, `10.99.0.0/24` ZeroTier overlay, `203.0.113.0/24` public).

## Components

| Component | Where | Role |
|---|---|---|
| Wazuh 4.14 all-in-one | LXC on Proxmox (`192.168.10.39`) | SIEM: agents, MikroTik syslog (udp/514), rules, Telegram integration, dashboards. Indexer bound to `127.0.0.1:9200` |
| Zabbix 7.0 LTS | VM on Proxmox (`192.168.10.50`) | Metrics & problems for routers, Proxmox and the Starlink fleet |
| Grafana 13 | same VM, port 3000 | 5 TV dashboards in a playlist (Zabbix plugin + Infinity) |
| Apache `/soc` alias | same VM | Serves `elcome-ships.json` / `elcome-live.json` to localhost and the Wazuh LXC only |
| `elcome-live.py` | same VM, cron every 5 min | Pulls ELCOME FleetView API → enriched JSON for Grafana and the bot |
| Telegram bot | Wazuh LXC, systemd | Button panel in the alert group; reads Zabbix API, Wazuh indexer, Starlink JSON |
| Office TV | mini PC, Brave in kiosk mode | Grafana playlist with `autofitpanels` |

## Data flows

```mermaid
sequenceDiagram
  participant R as MikroTik routers
  participant W as Wazuh
  participant Z as Zabbix
  participant E as ELCOME API
  participant G as Grafana
  participant T as Telegram group
  participant B as Bot
  R->>W: syslog (logins, TrapList adds, firewall)
  W->>T: custom-telegram.py (level ≥ threshold, throttled)
  Z->>R: SNMPv3 + REST (read-only)
  Z->>E: SCRIPT item (OAuth client credentials) every 5 min
  Z->>T: Zabbix Telegram media (problems)
  G->>Z: Zabbix plugin queries
  G->>G: Infinity → /soc/elcome-live.json
  T->>B: button press / command
  B->>Z: trigger.get / item.get (API token)
  B->>W: _search on wazuh-alerts-* (read-only role)
  B->>T: answer (auto-deleted after 10 min)
```

## TV playlist

| # | Dashboard | Content |
|---|---|---|
| 1 | Network | router status, uptime, L2TP sessions, CPU bars, temperature/RAM gauges, per-router traffic now/max, TrapList, active problems |
| 2 | Proxmox | host CPU/RAM/uptime, running/stopped counts, every VM/LXC in 4 columns, top 8 CPU/RAM |
| 3 | PPP connections | all PPP secrets of the edge router as online/offline with duration |
| 4 | Starlink fleet | online/offline/alerts/throughput/latency, monthly quota bar, top 15 by quota, offline list, ships in countries without Starlink, alerts in Bulgarian |
| 5 | Starlink map & quality | Geomap from H3 cells, alerts by type, quota forecast, worst links, recent reboots, daily usage |

## Security model

- Every integration uses a dedicated **read-only** identity.
- Secrets live in `root:root 0600` files (`/root/*.txt`, `/root/soc-bot.conf`) or Zabbix secret macros – never in templates or dashboards.
- The Wazuh indexer is not exposed; the bot runs inside the Wazuh LXC.
- The Starlink JSON is served only to `localhost` and the Wazuh LXC (`Require local` / `Require ip`).
- The bot answers only in the configured group chat.
