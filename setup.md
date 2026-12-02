# Setup

Order matters: Wazuh → Zabbix → routers → Grafana → Starlink → bot.
Commands are for Debian/Ubuntu, run as root. Replace example IPs/names with yours.

## 1. Wazuh → Telegram

1. Copy the integration:
   ```bash
   cp wazuh/telegram-integration/custom-telegram.py /var/ossec/integrations/custom-telegram.py
   chown root:wazuh /var/ossec/integrations/custom-telegram.py && chmod 750 /var/ossec/integrations/custom-telegram.py
   ```
2. Edit `CHAT_ID`, `DASHBOARD_URL`, `DEVICE_NAMES`, `AGENT_NAMES` at the top of the script.
3. Add to `/var/ossec/etc/ossec.conf` (the bot token lives **only** here):
   ```xml
   <integration>
     <name>custom-telegram</name>
     <hook_url>https://api.telegram.org/bot<TOKEN>/sendMessage</hook_url>
     <level>5</level>
     <alert_format>json</alert_format>
   </integration>
   ```
4. MikroTik syslog: `<remote><connection>syslog</connection><port>514</port><protocol>udp</protocol><allowed-ips>192.168.10.1</allowed-ips></remote>`
5. `systemctl restart wazuh-manager`
6. Optional: import `wazuh/dashboards/*.ndjson` in *Dashboards Management → Saved objects*.

## 2. Zabbix 7.0

1. Install Zabbix 7.0 LTS from the official repo (server, frontend, agent2, MySQL).
2. Import templates from `zabbix/templates/` (*Data collection → Templates → Import*).
3. Create a read-only user group (e.g. *Grafana (read-only)*) with **Read** on every host group, and a user `grafana` in it.
4. Telegram media type → your alert group; trigger action for the router host group.
5. Recommended: `systemctl edit zabbix-server` → `[Service] TimeoutStopSec=90` (avoids a stop/MySQL deadlock during unattended upgrades).

## 3. MikroTik (read-only)

Do this in Safe Mode.

```routeros
# SNMPv3, read-only, only from Zabbix
/snmp community add name=zabbix-ro security=private authentication-protocol=SHA1 \
    encryption-protocol=AES authentication-password=<AUTH> encryption-password=<PRIV> \
    addresses=192.168.10.50/32 read-access=yes write-access=no
/snmp set enabled=yes engine-id-suffix=<unique-per-router>

# REST API user without write policy
/user group add name=zabbix-read policy=read,api,rest-api
/user add name=zabbix-api group=zabbix-read password=<PASS> address=192.168.10.50/32
/ip service set www-ssl disabled=no address=192.168.10.50/32 certificate=<cert>
```

Templates used: *MikroTik by SNMP* (+ the custom ones above). Host macros: `{$SNMPV3...}`, `{$MT.API.USER}`, `{$MT.API.PASS}`.

## 4. Proxmox

```bash
pveum user add zabbix@pve
pveum aclmod / -user zabbix@pve -role PVEAuditor
pveum user token add zabbix@pve monitoring --privsep 0
```
Host with template *Proxmox VE by HTTP*, macros `{$PVE.URL.HOST}`, `{$PVE.TOKEN.ID}`, `{$PVE.TOKEN.SECRET}`.

## 5. Grafana

```bash
grafana cli --homepath /usr/share/grafana --pluginsDir /var/lib/grafana/plugins plugins install alexanderzobnin-zabbix-app
grafana cli --homepath /usr/share/grafana --pluginsDir /var/lib/grafana/plugins plugins install yesoreyeram-infinity-datasource
cp deploy/grafana/infinity-datasource.yaml /etc/grafana/provisioning/datasources/soc-infinity.yaml
systemctl restart grafana-server
```
Enable the Zabbix app, add a Zabbix data source (API token or the read-only user), import `grafana/dashboards/*.json`.
Create a playlist (30 s) and open it on the TV:

```
brave.exe --kiosk --user-data-dir=C:\SOC-TV "http://<grafana>:3000/playlists/play/<uid>?kiosk=true&autofitpanels=true&_dash.hideVariables=true&_dash.hideLinks=true&_dash.hidePlaylistNav=true"
```

To change a dashboard, edit the generator in `grafana/generators/` and run `python3 <name>.py`.

## 6. Starlink fleet (ELCOME FleetView)

1. In FleetView create an API key (client ID + secret). Put them on the Zabbix VM:
   ```bash
   printf '%s\n%s\n' '<CLIENT_ID>' '<SECRET>' > /root/elcome-api.txt && chmod 600 /root/elcome-api.txt
   ```
2. Ship map from the FleetView CSV export:
   ```bash
   mkdir -p /var/www/html/soc
   python3 starlink/csv2map.py fleet-export.csv /var/www/html/soc/elcome-ships.json
   cp deploy/apache/soc-local.conf /etc/apache2/conf-available/ && a2enconf soc-local && systemctl reload apache2
   ```
3. Zabbix: import `elcome-starlink.yaml`, create host *ELCOME Starlink* in group *Starlink*, set host macros `{$ELCOME.CID}` / `{$ELCOME.SECRET}` (secret text).
4. Enriched JSON for Grafana and the bot:
   ```bash
   apt-get install -y python3-pip && pip3 install h3 --break-system-packages
   cp starlink/elcome-live.py /usr/local/bin/ && chmod 700 /usr/local/bin/elcome-live.py
   cp deploy/cron/soc-elcome /etc/cron.d/ && python3 /usr/local/bin/elcome-live.py
   ```

## 7. Telegram bot (inside the Wazuh LXC)

1. Read-only indexer user (type the admin password when asked – it is not changed):
   ```bash
   read -s -p "Wazuh admin password: " A; echo
   P="Sb$(openssl rand -hex 12).Z9"; echo "$P" > /root/wazuh-bot-pass.txt; chmod 600 /root/wazuh-bot-pass.txt
   I=https://127.0.0.1:9200/_plugins/_security/api
   curl -sk -u "admin:$A" -X PUT $I/roles/soc_read -H 'Content-Type: application/json' \
     -d '{"cluster_permissions":["cluster_composite_ops_ro"],"index_permissions":[{"index_patterns":["wazuh-alerts-*"],"allowed_actions":["read"]}]}'
   curl -sk -u "admin:$A" -X PUT $I/internalusers/socbot -H 'Content-Type: application/json' -d "{\"password\":\"$P\"}"
   curl -sk -u "admin:$A" -X PUT $I/rolesmapping/soc_read -H 'Content-Type: application/json' -d '{"users":["socbot"]}'
   unset A
   ```
2. Zabbix: *Users → API tokens* → token for the read-only `grafana` user.
3. Config: copy `telegram-bot/config.example.json` to `/root/soc-bot.conf` (chmod 600) and fill it in. Leave `tg_token` empty to reuse the token from `ossec.conf`.
4. Install:
   ```bash
   cp telegram-bot/bot.py /usr/local/bin/soc-bot.py && chmod 700 /usr/local/bin/soc-bot.py
   cp deploy/systemd/soc-bot.service /etc/systemd/system/
   systemctl daemon-reload && systemctl enable --now soc-bot
   ```
5. In Telegram: make the bot a group **admin with only "Delete messages"**, then send `/panel` once.
   Commands: `/panel`, `/nopanel`, `/menu` (inline buttons).
