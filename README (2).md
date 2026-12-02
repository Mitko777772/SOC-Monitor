# Wazuh → Telegram

`custom-telegram.py` sends Wazuh alerts to a Telegram group in Bulgarian (MarkdownV2):

- severity icon + label like the Wazuh dashboard, rule descriptions translated (`RULE_BG`), MITRE technique names (`MITRE_BG`)
- source IP with country flag, city and provider (offline GeoLite2 DB or ip-api.com, cached 24 h)
- HTTP status explained, friendly names for agents and syslog devices
- throttle: same rule + agent + IP → one message per `THROTTLE_SECONDS`, bypassed from `THROTTLE_BYPASS_LEVEL`
- excluded noisy rules (`EXCLUDED_RULES`), optional raw log (`MAX_LOG_CHARS`)
- token taken from `<hook_url>` – nothing secret in the script

Install: [docs/setup.md](../../docs/setup.md#1-wazuh--telegram).
