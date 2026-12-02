[README.md](https://github.com/user-attachments/files/35732964/README.md)
<div align="center">

# 🛡️ SOC-Monitor

### Self-hosted Security Operations Center for a  office: one Proxmox host, zero cloud

**Wazuh SIEM · Zabbix 7 · Grafana 13 · Telegram bot · MikroTik · Proxmox · Starlink fleet**

![Wazuh](https://img.shields.io/badge/Wazuh-4.14-00a9e5?logo=wazuh&logoColor=white)
![Zabbix](https://img.shields.io/badge/Zabbix-7.0_LTS-d40000?logo=zabbix&logoColor=white)
![Grafana](https://img.shields.io/badge/Grafana-13-f46800?logo=grafana&logoColor=white)
![Proxmox](https://img.shields.io/badge/Proxmox-VE-e57000?logo=proxmox&logoColor=white)
![MikroTik](https://img.shields.io/badge/MikroTik-RouterOS_7-293239?logo=mikrotik&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-Bot-26a5e4?logo=telegram&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11+-3776ab?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

*Alerts in your pocket, dashboards on the wall, answers with one tap.*

</div>

---

## 📖 Table of contents

- [What is this?](#-what-is-this)
- [Features](#-features)
- [Architecture](#-architecture)
- [TV wall: 5 dashboards](#-tv-wall-5-dashboards)
- [Telegram: alerts and bot](#-telegram-alerts-and-bot)
- [Starlink fleet monitoring](#-starlink-fleet-monitoring)
- [Repository layout](#-repository-layout)
- [Quick start](#-quick-start)
- [Security by design](#-security-by-design)
- [Lessons learned](#-lessons-learned)
- [Roadmap](#-roadmap)
- [Резюме на български](#-резюме-на-български)

---

## 💡 What is this?

A complete, production-tested monitoring and security stack for a small company network, built entirely
from open-source tools on **a single Proxmox server**.

It answers three questions, all day, every day:

| Question | Answered by |
|---|---|
| 🔴 **Is someone attacking us?** | Wazuh SIEM: agents, MikroTik syslog, brute-force and port-scan detection, MITRE ATT&CK mapping |
| 🟡 **Is anything broken or about to break?** | Zabbix: routers, VPN tunnels, VMs, CPU/RAM/disk/temperature, a fleet of Starlink terminals |
| 🟢 **What is the status right now?** | Grafana on the office TV, plus a Telegram bot with a one-tap button panel |

The whole interface (alerts, dashboards, bot) is in **Bulgarian** for the local team. The code and docs are in English.

---

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### 🛡️ Wazuh SIEM
- Agents on servers + **MikroTik syslog** (udp/514) with custom decoders
- Custom rules for router logins, firewall **TrapList** additions and helpdesk events
- **Telegram alerts in Bulgarian** with severity icons, translated rule names, MITRE technique names
- **Geo-IP** for every attacker: 🇨🇳 country flag, city, provider
- Smart **throttling** (rule + agent + IP), noisy rules excluded, critical alerts always pass
- 2-week retention via ISM policy, custom SOC + TV dashboards

</td>
<td width="50%" valign="top">

### 📊 Zabbix + Grafana
- 3 MikroTik routers over **SNMPv3** + **RouterOS REST API**
- Proxmox host and **all VMs/containers** via a read-only API token
- Every **L2TP/OVPN/PPTP** user: online/offline and for how long
- Custom templates: TrapList size, L2TP sessions, PPP secrets, Starlink fleet
- **5 dashboards** generated from Python, playing on the office TV in kiosk mode
- Problems pushed to the same Telegram group

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🤖 Telegram bot
- **Persistent 8-button panel** under the chat input
- Per-router, Proxmox, helpdesk, Wazuh, Starlink and "everything" views
- Answers auto-delete after 10 min, so the alert stream stays clean
- Read-only access to Zabbix and the Wazuh indexer
- Zero external Python dependencies, one systemd unit

</td>
<td width="50%" valign="top">

### 🚢 Starlink fleet
- **90+ vessels** via the ELCOME FleetView API (OAuth2 client credentials)
- Live **world map** of ship positions (decoded from Starlink H3 cells)
- Monthly **quota usage and end-of-cycle forecast**
- Signal, packet loss, obstruction, reboots, software version
- 21 Starlink alert types translated to Bulgarian
- Ships sitting in **countries without Starlink service**

</td>
</tr>
</table>

---

## 🏗️ Architecture

```mermaid
flowchart LR
  subgraph PVE["🖥️ Proxmox host"]
    direction TB
    W["🛡️ Wazuh all-in-one (LXC)<br/>manager · indexer · dashboard"]
    B["🤖 Telegram bot<br/>(systemd, inside Wazuh LXC)"]
    Z["📊 Zabbix 7 + Grafana 13 (VM)"]
    H["🎫 Helpdesk VM<br/>(Wazuh agent)"]
  end

  R1["📡 MikroTik Core Edge"]
  R2["🔐 MikroTik RADIUS"]
  R3["🌐 MikroTik GW-Router"]
  E["🛰️ ELCOME FleetView API"]
  T[("💬 Telegram group")]
  TV["📺 Office TV<br/>(kiosk playlist)"]

  R1 & R2 & R3 -- "SNMPv3 + REST (read-only)" --> Z
  R3 -- "syslog udp/514" --> W
  H -- "agent" --> W
  E -- "OAuth2, every 5 min" --> Z
  W -- "alerts" --> T
  Z -- "problems" --> T
  B <-->|"buttons / answers"| T
  B -. "read-only" .-> W
  B -. "read-only API token" .-> Z
  Z --> TV
```

| Component | Runs on | Purpose |
|---|---|---|
| **Wazuh 4.14** (all-in-one) | LXC | SIEM; indexer bound to `127.0.0.1` only |
| **Zabbix 7.0 LTS** | VM | metrics, triggers, templates |
| **Grafana 13** | same VM | Zabbix plugin + Infinity data source, TV playlist |
| **elcome-live.py** | same VM, cron 5 min | enriches the Starlink API data into JSON |
| **Telegram bot** | Wazuh LXC, systemd | button panel in the alert group |

More detail: [`docs/architecture.md`](docs/architecture.md)

---

## 📺 TV wall: 5 dashboards

All dashboards are exactly **24 grid rows**, so Grafana's `autofitpanels` scales every one of them to fill the TV with no scrolling.
They rotate every 30 seconds in a kiosk playlist.

| # | Dashboard | What you see |
|:-:|---|---|
| 1 | 🌐 **Network** | router up/down, uptime, active L2TP sessions, CPU bars, temperature and RAM gauges, live/peak internet traffic per router, TrapList (blocked IPs) now and over time, active problems |
| 2 | 🖥️ **Proxmox** | host CPU/RAM/uptime, running vs stopped, **every VM and container** in 4 columns, top 8 by CPU and RAM |
| 3 | 🔌 **VPN connections** | every PPP secret on the edge router: 🟢 online since / 🔴 offline since |
| 4 | 🚢 **Starlink fleet** | online / offline / alerts / throughput / latency, fleet quota bar, top 15 by quota, offline ships, ships in countries without Starlink, alerts in Bulgarian |
| 5 | 🗺️ **Starlink map & quality** | world map of the fleet, alerts by type, quota forecast, weakest links, recent reboots, daily fleet usage |

> Dashboards are **generated from Python** (`grafana/generators/`), so a layout change is one edit plus `python3 gen.py`, not 40 clicks.

---

## 💬 Telegram: alerts and bot

### Alerts

```
🟢 НИСКО • Ниво 6
MikroTik: опит към затворен порт – IP добавен в TrapList

📡 Устройство: GW-Router (MikroTik) (192.168.10.1)
🕒 Време: 30.11.2026 14:02:25
🌐 Източник: 198.51.100.226:49946
📍 Локация: 🇨🇳 Zhengzhou, Henan, China
🏢 Доставчик: CNC Group CHINA169
🚪 Цел: 203.0.113.174:23
🆔 Правило: 100302 (×2)
🎯 MITRE: T1046 Сканиране на мрежови услуги
🔎 Отвори в Wazuh
```

### Bot panel

```
┌──────────────────┬──────────────────┐
│  📡 Edge          │  🔐 RADIUS        │
├──────────────────┼──────────────────┤
│  🌐 GW-Router     │  🖥 Proxmox       │
├──────────────────┼──────────────────┤
│  🎫 Zammad        │  🛡 Wazuh         │
├──────────────────┼──────────────────┤
│  🚢 Starlink      │  📋 Всичко        │
└──────────────────┴──────────────────┘
```

| Button | Shows |
|---|---|
| 📡 🔐 🌐 Routers | online, uptime, CPU, RAM, temperature, active Zabbix problems |
| 🖥 Proxmox | host load, running/stopped guests, problems |
| 🎫 Zammad | last 10 helpdesk security events |
| 🛡 Wazuh | last 24 h: totals by severity, top rules, top attacker IPs |
| 🚢 Starlink | offline ships, over quota, no-coverage countries, alerts |
| 📋 Всичко | every active problem across all systems |

Commands: `/panel` · `/nopanel` · `/menu`

---

## 🛰️ Starlink fleet monitoring

```mermaid
flowchart LR
  A["ELCOME FleetView API"] -->|"OAuth2 token"| B["Zabbix SCRIPT item<br/>(collect.js)"]
  A --> C["elcome-live.py<br/>(cron, 5 min)"]
  D["FleetView CSV export"] -->|"csv2map.py"| M[("elcome-ships.json<br/>service line → ship")]
  M --> B & C
  B --> Z["Zabbix: fleet totals +<br/>per-ship LLD items"]
  C --> J[("elcome-live.json")]
  J --> G["Grafana (Infinity):<br/>map, forecast, quality"]
  J --> T["Telegram bot"]
```

- **Positions:** Starlink reports an H3 cell (~10 km). It is decoded with `h3` and drawn on a Grafana Geomap.
- **Forecast:** current usage ÷ elapsed share of the billing cycle, so you know who will run out before it happens.
- **No-coverage detection:** country code from telemetry + blocked-country alerts.
- **Translations:** every Starlink alert flag mapped to a short Bulgarian label.

---

## 📁 Repository layout

```
SOC-Monitor/
├── wazuh/
│   ├── telegram-integration/   # custom-telegram.py: Bulgarian alerts, geo-IP, MITRE, throttle
│   └── dashboards/             # Wazuh Dashboard saved objects + generator
├── zabbix/templates/           # MikroTik TrapList · L2TP · PPP · ELCOME Starlink
├── grafana/
│   ├── generators/             # Python → dashboard JSON
│   └── dashboards/             # ready-to-import JSON
├── starlink/                   # FleetView collector, CSV → map converter
├── telegram-bot/               # bot.py + config example
├── deploy/                     # systemd · cron · Apache alias · Grafana provisioning
└── docs/                       # architecture · setup · troubleshooting
```

---

## 🚀 Quick start

> Full step-by-step guide: **[`docs/setup.md`](docs/setup.md)**

```text
1. Wazuh      → copy custom-telegram.py, add <integration> with your bot token in hook_url
2. Zabbix     → import zabbix/templates/*.yaml, create a read-only user group
3. MikroTik   → SNMPv3 read-only user + REST user without write policy (in Safe Mode!)
4. Proxmox    → PVEAuditor API token → "Proxmox VE by HTTP" template
5. Grafana    → Zabbix + Infinity plugins, import grafana/dashboards/*.json, create a playlist
6. Starlink   → API key → csv2map.py → elcome-live.py on cron
7. Bot        → read-only indexer user + Zabbix API token → systemd → /panel
```

**Requirements:** Proxmox VE · Wazuh 4.14 · Zabbix 7.0 LTS · Grafana 13 (`alexanderzobnin-zabbix-app` 6.x, `yesoreyeram-infinity-datasource`) · Python 3.11+ (`h3` for the map) · RouterOS 7

---

## 🔒 Security by design

| Principle | How |
|---|---|
| **Least privilege** | SNMPv3 authPriv read-only · RouterOS group `read,api,rest-api` · Proxmox `PVEAuditor` · Zabbix read-only API token · OpenSearch role limited to `wazuh-alerts-*:read` |
| **No secrets in code** | credentials in `root:0600` files and Zabbix secret macros; the Telegram token exists **only** in Wazuh's `hook_url` |
| **Nothing new exposed** | Wazuh indexer stays on `127.0.0.1`; the bot runs next to it instead of opening a port |
| **Locked-down internals** | Starlink JSON served only to localhost and the Wazuh LXC; management services allowed only from the Zabbix IP |
| **Bot scope** | answers only in one group chat; admin right limited to *Delete messages* |
| **Low noise** | throttling, excluded SCA rules, no alerts for individual VPN clients going offline |

---

## 🧠 Lessons learned

A selection. The full list with causes and fixes is in **[`docs/troubleshooting.md`](docs/troubleshooting.md)**.

- 🔁 Two MikroTiks with the **same SNMP engine ID** break SNMPv3 on one of them → `engine-id-suffix`.
- 🔑 A Telegram integration silently died because of a **hard-coded, revoked token** → one token, one place.
- 📦 Re-importing a Zabbix template **wipes template macros** → secrets go to host macros.
- 📉 Grafana dashboards of different heights scale unevenly on a TV → **every dashboard = 24 rows**.
- 🧾 FleetView CSV export starts with a **UTF-8 BOM** that eats the first column → `utf-8-sig`.
- ⌨️ Pasting `read -s` together with the next line makes **that line your password**.

---

## 🗺️ Roadmap

- [ ]  Global AuraNow (Starlink + VSAT) fleet, once an API is available
- [ ] Wazuh active response → push attacker IPs to the MikroTik TrapList automatically
- [ ] Wazuh attack statistics as a Grafana dashboard
- [ ] Bulgarian names for the stock Zabbix triggers

---

## 🇧🇬 Резюме на български

**SOC-Monitor** е система за сигурност и мониторинг  офис, изградена изцяло с безплатни инструменти върху **един Proxmox сървър**:

- 🛡️ **Wazuh** следи сървърите и рутерите и праща **известия в Telegram на български**: какво се е случило, откъде е атаката (държава, град, доставчик) и техниката по MITRE.
- 📊 **Zabbix + Grafana** следят рутерите MikroTik, всички виртуални машини, VPN потребителите и **Starlink флот от 90+ кораба**. Пет дашборда се въртят на **телевизора в офиса**.
- 🤖 **Telegram бот** с постоянен панел от 8 бутона: с едно натискане виждаш състоянието на всеки рутер, Proxmox, helpdesk, Wazuh или Starlink.
- 🔒 Всички достъпи са **само за четене**, паролите и токените **не са в кода**.

---

<div align="center">

**MIT License** · Built with ☕ and a lot of `curl`

</div>
