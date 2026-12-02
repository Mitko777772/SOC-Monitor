import json
DS = {"type": "alexanderzobnin-zabbix-datasource", "uid": "${DS_ZABBIX}"}
HOSTS = [("Edge", "/Edge/"), ("RADIUS", "/RADIUS/"), ("GW-Router", "/GW-Router/")]
_id = [0]
def nid():
    _id[0] += 1; return _id[0]

def fn(name, params=None, cat="Alias"):
    return {"def": {"name": name, "category": cat}, "params": params or [], "text": f"{name}({','.join(map(str, params or []))})", "added": False}

def base(ref, qtype="0"):
    return {"schema": 13, "queryType": qtype, "refId": ref, "datasource": DS,
            "group": {"filter": "MikroTik Routers"}, "host": {"filter": ""},
            "application": {"filter": ""}, "itemTag": {"filter": ""}, "item": {"filter": ""},
            "macro": {"filter": ""}, "functions": [], "trigger": {"filter": ""}, "countTriggersBy": "",
            "tags": {"filter": ""}, "proxy": {"filter": ""}, "textFilter": "", "evaltype": "0",
            "options": {"showDisabledItems": False, "skipEmptyValues": False, "disableDataAlignment": False,
                        "useZabbixValueMapping": False, "useTrends": "default", "count": False},
            "table": {"skipEmptyValues": False}, "resultFormat": "time_series",
            "itServiceFilter": "", "slaFilter": "", "itemids": ""}

AGG_DEF = {"name": "aggregateBy", "category": "Aggregate",
           "params": [{"name": "interval", "type": "string"},
                      {"name": "function", "type": "string", "options": ["avg", "min", "max", "sum", "count", "median", "first", "last"]}],
           "defaultParams": ["1m", "avg"]}
ALIAS_DEF = {"name": "setAlias", "category": "Alias", "params": [{"name": "alias", "type": "string"}], "defaultParams": []}
def tgt(ref, host, item, alias=None, avg=False):
    t = base(ref)
    if avg:
        t["functions"] = [{"def": AGG_DEF, "params": ["1m", "avg"], "text": "aggregateBy(1m, avg)", "added": False},
                          {"def": ALIAS_DEF, "params": [alias], "text": f"setAlias({alias})", "added": False}]
    t["host"] = {"filter": host}
    t["item"] = {"filter": item}
    return t

def per_host(item, avg=False):
    return [tgt(chr(65+i), h, item, name, avg) for i, (name, h) in enumerate(HOSTS)]

NAMES = {"A": "Edge", "B": "RADIUS", "C": "GW-Router"}
def panel(ptype, title, x, y, w, h, targets, fc=None, opts=None, desc="", rename=None, tf=None):
    fc = json.loads(json.dumps(fc or {"defaults": {}, "overrides": []}))
    if rename == "host":
        fc["defaults"]["displayName"] = "${__field.labels.host}"
    elif rename == "cpu":
        fc["defaults"]["displayName"] = "${__field.labels.host} · ${__field.labels.item}"
    elif rename == "traffic":
        fc["overrides"].append({"matcher": {"id": "byRegexp", "options": ".*received.*"},
            "properties": [{"id": "displayName", "value": "⬇ Изтегляне"}, {"id": "color", "value": {"mode": "fixed", "fixedColor": "#73BF69"}}]})
        fc["overrides"].append({"matcher": {"id": "byRegexp", "options": ".*sent.*"},
            "properties": [{"id": "displayName", "value": "⬆ Качване"}, {"id": "color", "value": {"mode": "fixed", "fixedColor": "#5794F2"}}]})
    return {"transformations": tf or [],"id": nid(), "type": ptype, "title": title, "description": desc, "datasource": DS,
            "gridPos": {"x": x, "y": y, "w": w, "h": h}, "targets": targets,
            "fieldConfig": fc, "options": opts or {}}

def stat_opts(color="background", text="value_and_name", graph="none"):
    return {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "orientation": "auto", "textMode": text, "colorMode": color, "graphMode": graph,
            "justifyMode": "center", "wideLayout": True, "showPercentChange": False}

panels = []
# ---- Ред 1: статус, uptime, тунел
status_fc = {"defaults": {"mappings": [{"type": "value", "options": {
        "1": {"text": "🟢 ОНЛАЙН", "color": "green", "index": 0},
        "0": {"text": "🔴 НЕ ОТГОВАРЯ", "color": "red", "index": 1}}}],
        "color": {"mode": "thresholds"},
        "thresholds": {"mode": "absolute", "steps": [{"color": "red", "value": None}, {"color": "green", "value": 1}]}},
        "overrides": []}
panels.append(panel("stat", "Състояние на рутерите", 0, 0, 9, 4, per_host("/^ICMP ping$/"), status_fc, stat_opts(),
                    "ICMP ping от Zabbix към всеки рутер", rename="host"))
up_fc = {"defaults": {"unit": "dtdurations", "decimals": 0, "color": {"mode": "fixed", "fixedColor": "#5794F2"}}, "overrides": []}
panels.append(panel("stat", "Работи без рестарт (uptime)", 9, 0, 7, 4, per_host("/^Uptime \\(network\\)$|^System uptime$|^Uptime$/"),
                    up_fc, stat_opts(color="value"), rename="host"))
tun_fc = {"defaults": {"mappings": [{"type": "value", "options": {
        "1": {"text": "🟢 ВДИГНАТ", "color": "green", "index": 0},
        "2": {"text": "🔴 ПАДНАЛ", "color": "red", "index": 1}}}],
        "color": {"mode": "thresholds"},
        "thresholds": {"mode": "absolute", "steps": [{"color": "red", "value": None}, {"color": "green", "value": 1}, {"color": "red", "value": 2}]}},
        "overrides": []}
panels.append(panel("stat", "Тунел Proxmox ↔ Edge", 20, 0, 4, 4,
                    [tgt("A", "/GW-Router/", "/^Interface l2tp-out1.*Operational status$/", "l2tp-out1")],
                    tun_fc, stat_opts(text="value"), rename="host"))

l2t = base("A"); l2t["group"] = {"filter": "MikroTik Routers"}; l2t["host"] = {"filter": "/Edge/"}; l2t["item"] = {"filter": "/L2TP/"}
l2_fc = {"defaults": {"unit": "none", "decimals": 0, "displayName": "активни", "color": {"mode": "fixed", "fixedColor": "#B877D9"}}, "overrides": []}
panels.append(panel("stat", "🔐 L2TP сесии (Edge)", 16, 0, 4, 4, [l2t], l2_fc,
                    dict(stat_opts(color="value", text="value", graph="none"), text={"valueSize": 40})))

# ---- Ред 2: CPU / температура / памет
def gauge_fc(unit, mx, steps):
    return {"defaults": {"unit": unit, "min": 0, "max": mx, "decimals": 0, "color": {"mode": "thresholds"},
            "thresholds": {"mode": "absolute", "steps": steps}}, "overrides": []}
gauge_opts = {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
              "orientation": "auto", "showThresholdLabels": False, "showThresholdMarkers": True, "sizing": "auto", "minVizHeight": 75}
pct_steps = [{"color": "green", "value": None}, {"color": "#EAB839", "value": 70}, {"color": "red", "value": 90}]
cpu_names = {"A": "Core Edge", "B": "RADIUS", "C": "GW-Router"}
cpu_t = [tgt(chr(65+i), h, "/CPU utilization$/", cpu_names[chr(65+i)], avg=True) for i, (n, h) in enumerate(HOSTS)]
cpu_fc = {"defaults": {"unit": "percent", "min": 0, "max": 100, "decimals": 0, "color": {"mode": "thresholds"},
          "thresholds": {"mode": "absolute", "steps": pct_steps}}, "overrides": []}
cpu_opts = {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "orientation": "horizontal", "displayMode": "gradient", "valueMode": "color", "namePlacement": "top",
            "showUnfilled": True, "sizing": "auto", "minVizHeight": 24, "maxVizHeight": 60, "text": {"titleSize": 18, "valueSize": 28}}
panels.append(panel("bargauge", "Натоварване на процесора (средно)", 0, 4, 8, 6, cpu_t, cpu_fc, cpu_opts))
panels.append(panel("gauge", "Температура", 8, 4, 8, 6, per_host("/[Tt]emperature$/"),
                    gauge_fc("celsius", 100, [{"color": "green", "value": None}, {"color": "#EAB839", "value": 60}, {"color": "red", "value": 75}]),
                    gauge_opts, rename="host"))
panels.append(panel("gauge", "Използвана памет", 16, 4, 8, 6, per_host("/^Memory utilization$/"),
                    gauge_fc("percent", 100, pct_steps), gauge_opts, rename="host"))

# ---- Ред 3: WAN трафик
def q_alias(ref, host, item, alias, mx=False):
    t = base(ref); t["host"] = {"filter": host}; t["item"] = {"filter": item}
    f = []
    if mx:
        f.append({"def": AGG_DEF, "params": ["1d", "max"], "text": "aggregateBy(1d, max)", "added": False})
    f.append({"def": ALIAS_DEF, "params": [alias], "text": f"setAlias({alias})", "added": False})
    t["functions"] = f
    return t

def traffic(title, x, host, iface):
    rx = f"/^Interface {iface}\\(.*\\): Bits received$/"
    tx = f"/^Interface {iface}\\(.*\\): Bits sent$/"
    t = [q_alias("A", host, rx, "⬇ Сега"), q_alias("B", host, tx, "⬆ Сега"),
         q_alias("E", host, rx, "⠀"),
         q_alias("C", host, rx, "⬇ Макс", True), q_alias("D", host, tx, "⬆ Макс", True)]
    fc = {"defaults": {"unit": "bps", "decimals": 1}, "overrides": [
        {"matcher": {"id": "byRegexp", "options": "^⬇.*"}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": "#73BF69"}}]},
        {"matcher": {"id": "byRegexp", "options": "^⬆.*"}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": "#5794F2"}}]},
        {"matcher": {"id": "byName", "options": "⠀"}, "properties": [
            {"id": "color", "value": {"mode": "fixed", "fixedColor": "#464C54"}},
            {"id": "mappings", "value": [{"type": "range", "options": {"from": -1e18, "to": 1e18, "result": {"text": "│", "color": "#464C54", "index": 0}}}]}]}]}
    o = stat_opts(color="value", text="value_and_name", graph="none")
    o["orientation"] = "vertical"
    o["text"] = {"titleSize": 13, "valueSize": 26}
    return [panel("stat", title, x, 10, 8, 5, t, fc, o)]

panels.extend(traffic("Интернет трафик – Edge (vlan-wan)", 0, "/Edge/", "vlan-wan"))
panels.extend(traffic("Интернет трафик – RADIUS (ether1)", 8, "/RADIUS/", "ether1"))
panels.extend(traffic("Интернет трафик – GW-Router (ether1)", 16, "/GW-Router/", "ether1"))

# ---- Ред 4: капанът
trap_t = [tgt(chr(65+i), h, "/TrapAddress/") for i, (n, h) in enumerate(HOSTS)]
trap_fc = {"defaults": {"unit": "none", "decimals": 0, "displayName": "${__field.labels.host}",
           "color": {"mode": "thresholds"},
           "thresholds": {"mode": "absolute", "steps": [{"color": "#5794F2", "value": None}, {"color": "#FF9830", "value": 1500}, {"color": "red", "value": 3000}]}},
           "overrides": []}
panels.append(panel("stat", "🪤 В капана сега (TrapAddress)", 0, 15, 8, 6, trap_t, trap_fc,
                    dict(stat_opts(color="value", graph="none"), text={"titleSize": 13, "valueSize": 34}), "Брой IP адреси, блокирани в TrapAddress на всеки рутер (обновява се на 5 мин.)"))
trap_ts_fc = {"defaults": {"unit": "none", "decimals": 0, "displayName": "${__field.labels.host}", "min": 0,
              "custom": {"drawStyle": "line", "lineWidth": 2, "fillOpacity": 15, "gradientMode": "opacity",
                         "showPoints": "never", "lineInterpolation": "smooth", "spanNulls": True},
              "color": {"mode": "palette-classic"}}, "overrides": []}
panels.append(panel("timeseries", "🪤 Капанът във времето", 8, 15, 8, 6, trap_t, trap_ts_fc,
                    {"legend": {"showLegend": True, "displayMode": "list", "placement": "bottom", "calcs": ["lastNotNull", "max"]},
                     "tooltip": {"mode": "multi", "sort": "desc"}}))

# ---- Ред 4: активни проблеми
prob = base("A", "5")
prob["options"].update({"minSeverity": 0, "showProblems": "problems", "acknowledged": 2, "sortProblems": "default",
                        "limit": 50, "hostsInMaintenance": False, "hostProxy": False, "useTimeRange": False,
                        "severities": [0, 1, 2, 3, 4, 5]})
prob["resultFormat"] = "table"
panels.append({"id": nid(), "type": "alexanderzobnin-zabbix-triggers-panel", "title": "Активни проблеми по рутерите",
               "datasource": DS, "gridPos": {"x": 16, "y": 15, "w": 8, "h": 6}, "targets": [prob],
               "options": {"hostField": True, "hostTechNameField": False, "hostGroups": False, "hostProxy": False,
                           "showTags": True, "statusField": True, "statusIcon": True, "severityField": True,
                           "ackField": True, "ageField": True, "descriptionField": False, "descriptionAtNewLine": False,
                           "hostsInMaintenance": True, "showTriggers": "all triggers", "sortProblems": "lastchange",
                           "limit": 50, "fontSize": "120%", "pageSize": 10, "problemTimeline": True,
                           "highlightBackground": True, "highlightNewEvents": True, "highlightNewerThan": "1h",
                           "customLastChangeFormat": False, "lastChangeFormat": "", "resizedColumns": [],
                           "markAckEvents": True, "ackEventColor": "rgb(56, 219, 156)", "okEventColor": "rgb(56, 189, 113)",
                           "triggerSeverity": [
                               {"priority": 0, "severity": "Некласифицирано", "color": "rgb(108, 108, 108)", "show": True},
                               {"priority": 1, "severity": "Информация", "color": "rgb(120, 158, 183)", "show": True},
                               {"priority": 2, "severity": "Внимание", "color": "rgb(175, 180, 36)", "show": True},
                               {"priority": 3, "severity": "Средно", "color": "rgb(255, 137, 30)", "show": True},
                               {"priority": 4, "severity": "Високо", "color": "rgb(255, 101, 72)", "show": True},
                               {"priority": 5, "severity": "Бедствие", "color": "rgb(215, 0, 0)", "show": True}]}})

dash = {
  "__inputs": [{"name": "DS_ZABBIX", "label": "Zabbix", "description": "Zabbix data source",
                "type": "datasource", "pluginId": "alexanderzobnin-zabbix-datasource", "pluginName": "Zabbix"}],
  "__requires": [{"type": "datasource", "id": "alexanderzobnin-zabbix-datasource", "name": "Zabbix", "version": "5.0.0"},
                 {"type": "panel", "id": "alexanderzobnin-zabbix-triggers-panel", "name": "Zabbix Problems", "version": "5.0.0"}],
  "title": "SOC Monitor – Мрежа", "uid": "soc-network", "tags": ["soc", "mikrotik", "zabbix"],
  "timezone": "browser", "editable": True, "graphTooltip": 1, "refresh": "30s",
  "time": {"from": "now-6h", "to": "now"}, "schemaVersion": 39, "version": 22,
  "panels": panels, "templating": {"list": []}, "annotations": {"list": []}, "links": []}
json.dump(dash, open("soc-network.json", "w"), ensure_ascii=False, indent=1)
print(len(panels), "panels")
