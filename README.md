# Starlink fleet (ELCOME FleetView API)

- `collect.js` – the Zabbix SCRIPT item body (also embedded in `zabbix/templates/elcome-starlink.yaml`): OAuth client credentials → telemetry + data usage → fleet totals and per-ship values for LLD.
- `csv2map.py` – converts the FleetView CSV export into `elcome-ships.json` (service line → ship name, terminal ID, quota). Re-run when ships are added.
- `elcome-live.py` – cron job producing `elcome-live.json` for Grafana (Infinity) and the bot:
  - approximate positions from Starlink `h3CellId` (needs `pip install h3`)
  - signal, ping drop, obstruction, uptime, software version, country
  - 21 Starlink alert types translated to Bulgarian
  - month-end quota forecast, daily fleet usage
  - ships in countries without Starlink (`NOSL` list + blocked-country alerts)
- `ships.example.json` – format example (the real file is git-ignored).

Credentials: `/root/elcome-api.txt` (line 1 client ID, line 2 secret, chmod 600).
