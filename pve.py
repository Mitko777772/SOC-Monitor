import json
exec(open('gen.py').read().split('panels = []')[0])   # взимаме DS, base, AGG_DEF, ALIAS_DEF, stat_opts...
G = "Proxmox"
TOP_DEF = {"name": "top", "category": "Filter",
           "params": [{"name": "number", "type": "int"},
                      {"name": "value", "type": "string", "options": ["avg", "min", "max", "sum", "count", "median", "first", "last"]}],
           "defaultParams": [5, "avg"]}
def q(ref, item, top=None):
    t = base(ref); t["group"] = {"filter": G}; t["host"] = {"filter": "Proxmox HP сървър"}; t["item"] = {"filter": item}
    if top: t["functions"] = [{"def": TOP_DEF, "params": [top, "avg"], "text": f"top({top}, avg)", "added": False}]
    return t
SHORT = [{"id": "renameByRegex", "options": {"regex": "^(?:LXC|VM) \\[[^/]+/(.+?) \\((?:lxc|qemu)/\\d+\\)\\]: .*$", "renamePattern": "$1"}}]
P = []
def add(p): p["id"] = len(P) + 1; P.append(p)
def pnl(t, title, x, y, w, h, tg, fc, op, tf=None):
    return {"type": t, "title": title, "datasource": DS, "gridPos": {"x": x, "y": y, "w": w, "h": h},
            "targets": tg, "fieldConfig": fc, "options": op, "transformations": tf or []}
pct = [{"color": "green", "value": None}, {"color": "#EAB839", "value": 70}, {"color": "red", "value": 90}]
gopts = {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}, "showThresholdMarkers": True, "sizing": "auto"}

# ---- Ред 1: хостът
add(pnl("gauge", "🖥 CPU на HP сървъра", 0, 0, 5, 4, [q("A", "/^Node \\[.*\\]: CPU, usage$/")],
        {"defaults": {"unit": "percent", "min": 0, "max": 100, "decimals": 0, "displayName": "48 ядра", "color": {"mode": "thresholds"},
                      "thresholds": {"mode": "absolute", "steps": pct}}, "overrides": []}, gopts))
add(pnl("stat", "🧠 RAM на HP сървъра", 5, 0, 5, 4, [q("A", "/^Node \\[.*\\]: Memory, used$/"), q("B", "/^Node \\[.*\\]: Memory, total$/")],
        {"defaults": {"unit": "bytes", "decimals": 1, "color": {"mode": "fixed", "fixedColor": "#5794F2"}},
         "overrides": [{"matcher": {"id": "byFrameRefID", "options": "A"}, "properties": [{"id": "displayName", "value": "заета"}]},
                       {"matcher": {"id": "byFrameRefID", "options": "B"}, "properties": [{"id": "displayName", "value": "общо"}, {"id": "color", "value": {"mode": "fixed", "fixedColor": "#8E8E8E"}}]}]},
        dict(stat_opts(color="value", text="value_and_name"), text={"titleSize": 13, "valueSize": 28})))
add(pnl("stat", "⏱ Сървърът работи от", 10, 0, 5, 4, [q("A", "/^Node \\[.*\\]: Uptime$/")],
        {"defaults": {"unit": "dtdurations", "decimals": 0, "displayName": "uptime", "color": {"mode": "fixed", "fixedColor": "#5794F2"}}, "overrides": []},
        dict(stat_opts(color="value", text="value"), text={"valueSize": 32})))
cnt_tf = [{"id": "reduce", "options": {"mode": "seriesToRows", "reducers": ["lastNotNull"]}},
          {"id": "filterByValue", "options": {"type": "include", "match": "any",
           "filters": [{"fieldName": "Last *", "config": {"id": "greater", "options": {"value": 0}}}]}}]
cnt_opts = dict(stat_opts(color="value", text="value"), text={"valueSize": 48})
cnt_opts["reduceOptions"] = {"calcs": ["count"], "fields": "/^Last/", "values": False}
add(pnl("stat", "🟢 Работят", 15, 0, 4, 4, [q("A", "/^(LXC|VM) .*: Uptime$/")],
        {"defaults": {"unit": "none", "decimals": 0, "color": {"mode": "fixed", "fixedColor": "#73BF69"}}, "overrides": []}, cnt_opts, cnt_tf))
stop_tf = json.loads(json.dumps(cnt_tf)); stop_tf[1]["options"]["filters"][0]["config"] = {"id": "lowerOrEqual", "options": {"value": 0}}
add(pnl("stat", "⚪ Спрени", 19, 0, 5, 4, [q("A", "/^(LXC|VM) .*: Uptime$/")],
        {"defaults": {"unit": "none", "decimals": 0, "color": {"mode": "fixed", "fixedColor": "#8E8E8E"}}, "overrides": []}, cnt_opts, stop_tf))

# ---- Ред 2: всички машини в 3 колони (работещите отпред, спрените накрая)
def col_tf(lo, hi):
    return SHORT + [
        {"id": "reduce", "options": {"mode": "seriesToRows", "reducers": ["lastNotNull"]}},
        {"id": "sortBy", "options": {"sort": [{"field": "Last *", "desc": True}]}},
        {"id": "calculateField", "options": {"mode": "index", "alias": "idx", "replaceFields": False}},
        {"id": "filterByValue", "options": {"type": "include", "match": "all", "filters": [
            {"fieldName": "idx", "config": {"id": "greaterOrEqual", "options": {"value": lo}}},
            {"fieldName": "idx", "config": {"id": "lower", "options": {"value": hi}}}]}},
        {"id": "organize", "options": {"excludeByName": {"idx": True}, "renameByName": {"Field": "Машина", "Last *": "Статус"}}}]
col_fc = {"defaults": {"custom": {"align": "auto", "cellOptions": {"type": "auto"}}},
          "overrides": [
            {"matcher": {"id": "byName", "options": "Машина"}, "properties": [{"id": "custom.cellOptions", "value": {"type": "color-text"}}, {"id": "color", "value": {"mode": "fixed", "fixedColor": "#D8D9DA"}}]},
            {"matcher": {"id": "byName", "options": "Статус"}, "properties": [
                {"id": "unit", "value": "dtdurations"}, {"id": "decimals", "value": 0}, {"id": "custom.align", "value": "right"},
                {"id": "custom.cellOptions", "value": {"type": "color-text"}}, {"id": "color", "value": {"mode": "thresholds"}},
                {"id": "thresholds", "value": {"mode": "absolute", "steps": [{"color": "#6E7178", "value": None}, {"color": "#73BF69", "value": 1}]}},
                {"id": "mappings", "value": [{"type": "range", "options": {"from": -1, "to": 0, "result": {"text": "○ спряна", "color": "#6E7178", "index": 0}}}]}]}]}
col_opts = {"showHeader": False, "cellHeight": "sm", "footer": {"show": False}}
titles = ["📦 Машини  (🟢 работи от · ○ спряна)", " ", " ", " "]
for k in range(4):
    p = pnl("table", titles[k], k * 6, 4, 6, 11, [q("A", "/^(LXC|VM) .*: Uptime$/")], col_fc, col_opts, col_tf(k * 8, (k + 1) * 8))
    add(p)

# ---- Ред 3: топ натоварване
bopts = {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}, "orientation": "horizontal",
         "displayMode": "gradient", "valueMode": "color", "namePlacement": "left", "showUnfilled": True,
         "sizing": "auto", "minVizHeight": 14, "maxVizHeight": 30, "text": {"titleSize": 13, "valueSize": 15}}
add(pnl("bargauge", "🔥 Топ 8 по CPU", 0, 15, 12, 9, [q("A", "/^(LXC|VM) .*: CPU usage$/", top=8)],
        {"defaults": {"unit": "percent", "min": 0, "max": 100, "decimals": 1, "color": {"mode": "thresholds"},
                      "thresholds": {"mode": "absolute", "steps": pct}}, "overrides": []}, bopts, SHORT))
add(pnl("bargauge", "🧠 Топ 8 по RAM", 12, 15, 12, 9, [q("A", "/^(LXC|VM) .*: Memory usage$/", top=8)],
        {"defaults": {"unit": "bytes", "min": 0, "decimals": 1, "color": {"mode": "continuous-BlPu"}}, "overrides": []}, bopts, SHORT))

dash = {"__inputs": [{"name": "DS_ZABBIX", "label": "Zabbix", "type": "datasource", "pluginId": "alexanderzobnin-zabbix-datasource", "pluginName": "Zabbix"}],
        "title": "SOC Monitor – Proxmox", "uid": "soc-proxmox", "tags": ["soc", "proxmox", "zabbix"],
        "timezone": "browser", "editable": True, "refresh": "30s", "time": {"from": "now-6h", "to": "now"},
        "schemaVersion": 39, "version": 3, "panels": P, "templating": {"list": []}, "annotations": {"list": []}}
json.dump(dash, open("soc-proxmox.json", "w"), ensure_ascii=False, indent=1)
print(len(P), "panels")
