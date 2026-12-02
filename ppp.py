import json
exec(open('gen.py').read().split('panels = []')[0])
def q(ref, item):
    t = base(ref); t["host"] = {"filter": "/Edge/"}; t["item"] = {"filter": item}; return t
SHORT = [{"id": "renameByRegex", "options": {"regex": "^PPP \\[(.+)\\]: .*$", "renamePattern": "$1"}}]
P = []
def add(p): p["id"] = len(P) + 1; P.append(p)
def pnl(t, title, x, y, w, h, tg, fc, op, tf=None):
    return {"type": t, "title": title, "datasource": DS, "gridPos": {"x": x, "y": y, "w": w, "h": h},
            "targets": tg, "fieldConfig": fc, "options": op, "transformations": tf or []}
UP, OFF = "/: онлайн от$/", "/: офлайн от$/"
def cnt(title, x, w, item, color):
    tf = [{"id": "reduce", "options": {"mode": "seriesToRows", "reducers": ["lastNotNull"]}},
          {"id": "filterByValue", "options": {"type": "include", "match": "any", "filters": [{"fieldName": "Last *", "config": {"id": "greater", "options": {"value": 0}}}]}}]
    o = dict(stat_opts(color="value", text="value"), text={"valueSize": 48})
    o["reduceOptions"] = {"calcs": ["count"], "fields": "/^Last/", "values": False}
    add(pnl("stat", title, x, 0, w, 3, [q("A", item)], {"defaults": {"unit": "none", "decimals": 0, "color": {"mode": "fixed", "fixedColor": color}}, "overrides": []}, o, tf))
cnt("🟢 Активни", 0, 8, UP, "#73BF69")
cnt("🔴 Неактивни", 8, 8, OFF, "#F2495C")
add(pnl("stat", "🔐 L2TP сесии в момента", 16, 0, 8, 3, [dict(q("A", "L2TP активни сесии"))],
        {"defaults": {"unit": "none", "decimals": 0, "displayName": "активни", "color": {"mode": "fixed", "fixedColor": "#B877D9"}}, "overrides": []},
        dict(stat_opts(color="value", text="value"), text={"valueSize": 48})))
ROWS = 20
def col_tf(item_desc, lo, hi):
    return SHORT + [
        {"id": "reduce", "options": {"mode": "seriesToRows", "reducers": ["lastNotNull"]}},
        {"id": "filterByValue", "options": {"type": "include", "match": "any", "filters": [{"fieldName": "Last *", "config": {"id": "greater", "options": {"value": 0}}}]}},
        {"id": "sortBy", "options": {"sort": [{"field": "Last *", "desc": item_desc}]}},
        {"id": "calculateField", "options": {"mode": "index", "alias": "idx", "replaceFields": False}},
        {"id": "filterByValue", "options": {"type": "include", "match": "all", "filters": [
            {"fieldName": "idx", "config": {"id": "greaterOrEqual", "options": {"value": lo}}},
            {"fieldName": "idx", "config": {"id": "lower", "options": {"value": hi}}}]}},
        {"id": "organize", "options": {"excludeByName": {"idx": True}, "renameByName": {"Field": "Връзка", "Last *": "Време"}}}]
def col_fc(steps):
    return {"defaults": {"custom": {"align": "auto", "cellOptions": {"type": "auto"}}},
            "overrides": [
              {"matcher": {"id": "byName", "options": "Връзка"}, "properties": [{"id": "custom.cellOptions", "value": {"type": "color-text"}}, {"id": "color", "value": {"mode": "fixed", "fixedColor": "#D8D9DA"}}]},
              {"matcher": {"id": "byName", "options": "Време"}, "properties": [
                  {"id": "unit", "value": "dtdurations"}, {"id": "decimals", "value": 0}, {"id": "custom.align", "value": "right"}, {"id": "custom.width", "value": 105},
                  {"id": "custom.cellOptions", "value": {"type": "color-text"}}, {"id": "color", "value": {"mode": "thresholds"}},
                  {"id": "thresholds", "value": {"mode": "absolute", "steps": steps}}]}]}
opts = {"showHeader": False, "cellHeight": "sm", "footer": {"show": False}}
green = [{"color": "#73BF69", "value": None}]
red = [{"color": "#FADE2A", "value": None}, {"color": "#FF9830", "value": 3600}, {"color": "#F2495C", "value": 86400}, {"color": "#6E7178", "value": 2592000}]
for k in range(3):
    add(pnl("table", "🟢 Активни · онлайн от" if k == 0 else " ", k * 4, 3, 4, 21, [q("A", UP)], col_fc(green), opts, col_tf(True, k * ROWS, (k + 1) * ROWS)))
for k in range(3):
    add(pnl("table", "🔴 Неактивни · офлайн от (най-скоро паднали отгоре)" if k == 0 else " ", 12 + k * 4, 3, 4, 21, [q("A", OFF)], col_fc(red), opts, col_tf(False, k * ROWS, (k + 1) * ROWS)))
dash = {"__inputs": [{"name": "DS_ZABBIX", "label": "Zabbix", "type": "datasource", "pluginId": "alexanderzobnin-zabbix-datasource", "pluginName": "Zabbix"}],
        "title": "SOC Monitor – Връзки (Edge)", "uid": "soc-ppp", "tags": ["soc", "mikrotik", "ppp"],
        "timezone": "browser", "editable": True, "refresh": "30s", "time": {"from": "now-6h", "to": "now"},
        "schemaVersion": 39, "version": 2, "panels": P, "templating": {"list": []}, "annotations": {"list": []}}
json.dump(dash, open("soc-ppp.json", "w"), ensure_ascii=False, indent=1)
print(len(P), "panels")
