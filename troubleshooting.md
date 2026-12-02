# Troubleshooting / lessons learned

Real problems hit while building this, and the fix.

## Wazuh
| Symptom | Cause | Fix |
|---|---|---|
| `wazuh-manager` won't start in an unprivileged LXC | open-files limit | systemd override `LimitNOFILE=65536`, `TimeoutStartSec=300` |
| Upgrade fails half-way | LXC disk full | `apt-get clean`, `pct resize <id> rootfs +10G`, rerun |
| Telegram silent | script had a hard-coded, revoked token | read the token from `hook_url` only |
| Telegram silent after fix | throttle file owned by root | delete it / make it writable for `wazuh` |
| Bot can't reach indexer (`curl` → `000`) | indexer bound to `127.0.0.1` | keep it that way – run the bot inside the Wazuh LXC |
| Pasting `read -s` + next line together → `Unauthorized` | `read` swallowed the next pasted line as the password | paste `read -s` alone, type, Enter, then the rest |

## Zabbix
| Symptom | Cause | Fix |
|---|---|---|
| SNMPv3 on a second MikroTik stops after adding the first | identical SNMP engine ID | `/snmp set engine-id-suffix=<unique>` |
| REST "CA not found" | `www-ssl` needs a certificate | create a CA + server cert first |
| REST `not allowed (9)` | group missing `api` policy | `policy=read,api,rest-api` |
| Server hangs during unattended-upgrade | stop timeout vs MySQL restart | `TimeoutStopSec=90` |
| Template import: invalid UUID | UUIDs must be UUIDv4 hex | `uuid.uuid4().hex` |
| Template import: invalid name | technical name must be ASCII | Cyrillic only in visible name |
| Re-importing a template wipes your macros | template macros are overwritten | keep secrets as **host** macros |
| `High error rate` on a WireGuard interface | RouterOS counts drops to unreachable peers as tx-errors | check peers' last-handshake; raise `{$IF.ERRORS.WARN:"wireguard1"}` on the host if it is noise |

## Grafana
| Symptom | Cause | Fix |
|---|---|---|
| Zabbix plugin "signature/manifest" error | partial install | reinstall with explicit `--pluginsDir` |
| `reading '0'` / empty panels from a generated dashboard | old query format | use schema 13 query objects with *all* fields |
| Functions ignored | functions need the full `def` object | see `base()` / `setAlias` in `gen.py` |
| Everything "No data" on a new dashboard | Grafana's Zabbix user can't see the new host group | give the read-only group **Read** on it, wait 1–2 min (plugin cache) |
| Regex item filter shows wrong items | `/L2TP/` also matched PPP items | use the exact item name |
| Bar chart x-axis shows "28.1 GB" | `dd.mm` labels parsed as numbers | use `dd/mm` |
| TV dashboards scale differently | different heights | make every dashboard exactly 24 rows + `autofitpanels=true` |

## ELCOME FleetView
| Symptom | Cause | Fix |
|---|---|---|
| Ship names broken / first column missing | CSV export has a UTF-8 BOM | decode with `utf-8-sig` |
| `elcome-ships.json` → 404 | no default vhost for the path | Apache `Alias /soc` |
| Ships with no telemetry vanish from the offline list | no timestamp | age = 999999999 + value mapping "no data" |
| `obstructionPercentTime` looks tiny | already a percent, not a fraction | unit `percent` |
| "No Starlink in this country" not an API alert | FleetView derives it from `countryCode` | country list `NOSL` in `elcome-live.py` + the blocked-country alerts |
