# Telegram bot

Persistent button panel in the alert group. Each button answers with a fresh status message that is
auto-deleted after `keep_seconds` (default 10 min); the button press itself is deleted immediately,
so the alert stream stays clean.

| Button | Source | Shows |
|---|---|---|
| 📡 Edge / 🔐 RADIUS / 🌐 GW-Router | Zabbix API | ping, uptime, CPU, RAM, temperature, active problems |
| 🖥 Proxmox | Zabbix API | host CPU/RAM/uptime, running/stopped guests, problems |
| 🎫 Zammad | Wazuh indexer | last 10 helpdesk events (7 days) |
| 🛡 Wazuh | Wazuh indexer | last 24 h: totals by level, top rules, top source IPs |
| 🚢 Starlink | `elcome-live.json` | offline ships, over quota, countries without Starlink, alerts |
| 📋 Всичко | all | every active Zabbix problem + summary |

Commands: `/panel` (show keyboard), `/nopanel` (hide), `/menu` (inline buttons under one message).

Requirements: the bot must be a group admin with **Delete messages** (also lets it see button presses
with privacy mode on). It only answers in `chat_id`. No external Python packages.

Setup: see [docs/setup.md](../docs/setup.md#7-telegram-bot-inside-the-wazuh-lxc).
