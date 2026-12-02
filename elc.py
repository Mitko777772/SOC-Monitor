import json
exec(open('gen.py').read().split('panels = []')[0])
def q(ref, item, top=None):
    t = base(ref); t["group"] = {"filter": "Starlink"}; t["host"] = {"filter": "ELCOME Starlink"}; t["item"] = {"filter": item}
    if top:
        t["functions"] = [{"def": {"name": "top", "category": "Filter", "params": [{"name": "number", "type": "int"}, {"name": "value", "type": "string", "options": ["avg", "min", "max", "last"]}], "defaultParams": [5, "avg"]},
                           "params": [top, "avg"], "text": f"top({top}, avg)", "added": False}]
    return t
SHORT = [{"id": "renameByRegex", "options": {"regex": "^ELC \\[(.+)\\]: .*$", "renamePattern": "$1"}}]
P = []
def add(p): p["id"] = len(P) + 1; P.append(p)
def pnl(t, title, x, y, w, h, tg, fc, op, tf=None):
    return {"type": t, "title": title, "datasource": DS, "gridPos": {"x": x, "y": y, "w": w, "h": h}, "targets": tg, "fieldConfig": fc, "options": op, "transformations": tf or []}
def big(title, x, item, unit, color, dec=0):
    add(pnl("stat", title, x, 0, 4, 4, [q("A", item)], {"defaults": {"unit": unit, "decimals": dec, "displayName": " ", "color": {"mode": "fixed", "fixedColor": color}}, "overrides": []},
            dict(stat_opts(color="value", text="value"), text={"valueSize": 44})))
big("🟢 Онлайн", 0, "Флот: онлайн", "none", "#73BF69")
big("🔴 Офлайн", 4, "Флот: офлайн", "none", "#F2495C")
big("⚠ С предупреждения", 8, "Флот: с предупреждения", "none", "#FF9830")
big("⬇ Общо изтегляне", 12, "Флот: общо изтегляне", "Mbits", "#73BF69", 1)
big("⬆ Общо качване", 16, "Флот: общо качване", "Mbits", "#5794F2", 1)
big("⏱ Средна латентност", 20, "Флот: средна латентност", "ms", "#B877D9")
# месечно потребление
add(pnl("bargauge", "📊 Потребление този месец (сбор от квотите)", 0, 4, 24, 3, [q("A", "Флот: % от квотата")],
        {"defaults": {"unit": "percent", "min": 0, "max": 100, "decimals": 0, "displayName": " ", "color": {"mode": "thresholds"},
                      "thresholds": {"mode": "absolute", "steps": [{"color": "#73BF69", "value": None}, {"color": "#FADE2A", "value": 80}, {"color": "#F2495C", "value": 100}]}}, "overrides": []},
        {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}, "orientation": "horizontal", "displayMode": "lcd", "valueMode": "color",
         "namePlacement": "hidden", "showUnfilled": True, "sizing": "auto", "text": {"valueSize": 24}}))
# топ по %
add(pnl("bargauge", "🔝 Топ 15 по % от квотата", 0, 7, 10, 17, [q("A", "/: % от квотата$/", top=15)],
        {"defaults": {"unit": "percent", "min": 0, "max": 150, "decimals": 0, "color": {"mode": "thresholds"},
                      "thresholds": {"mode": "absolute", "steps": [{"color": "#73BF69", "value": None}, {"color": "#FADE2A", "value": 80}, {"color": "#F2495C", "value": 100}]}}, "overrides": []},
        {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}, "orientation": "horizontal", "displayMode": "gradient", "valueMode": "color",
         "namePlacement": "left", "showUnfilled": True, "sizing": "auto", "minVizHeight": 14, "maxVizHeight": 30, "text": {"titleSize": 13, "valueSize": 15}}, SHORT))
def lst(title, x, w, item, unit, filt, steps, desc):
    tf = SHORT + [{"id": "reduce", "options": {"mode": "seriesToRows", "reducers": ["lastNotNull"]}},
                  {"id": "filterByValue", "options": {"type": "include", "match": "any", "filters": [{"fieldName": "Last *", "config": {"id": "greater", "options": {"value": filt}}}]}},
                  {"id": "sortBy", "options": {"sort": [{"field": "Last *", "desc": desc}]}},
                  {"id": "organize", "options": {"renameByName": {"Field": "Кораб", "Last *": "Стойност"}}}]
    fc = {"defaults": {"custom": {"align": "auto", "cellOptions": {"type": "auto"}}}, "overrides": [
        {"matcher": {"id": "byName", "options": "Кораб"}, "properties": [{"id": "custom.cellOptions", "value": {"type": "color-text"}}, {"id": "color", "value": {"mode": "fixed", "fixedColor": "#D8D9DA"}}]},
        {"matcher": {"id": "byName", "options": "Стойност"}, "properties": [{"id": "unit", "value": unit}, {"id": "decimals", "value": 0}, {"id": "custom.align", "value": "right"}, {"id": "custom.width", "value": 110},
            {"id": "custom.cellOptions", "value": {"type": "color-text"}}, {"id": "color", "value": {"mode": "thresholds"}}, {"id": "thresholds", "value": {"mode": "absolute", "steps": steps}},
            {"id": "mappings", "value": [{"type": "range", "options": {"from": 999999000, "to": 1e12, "result": {"text": "няма данни", "color": "#6E7178", "index": 0}}}]}]}]}
    add(pnl("table", title, x, 7, w, 17, [q("A", item)], fc, {"showHeader": False, "cellHeight": "sm", "footer": {"show": False}}, tf))
lst("🔴 Офлайн · без телеметрия от", 10, 7, "/: без телеметрия от$/", "dtdurations", 600,
    [{"color": "#FF9830", "value": None}, {"color": "#F2495C", "value": 86400}, {"color": "#6E7178", "value": 2592000}], False)
DSI = {"type": "yesoreyeram-infinity-datasource", "uid": "soc-infinity"}
P[-1]["gridPos"]["h"] = 10
add({"type": "table", "title": "🚫 В държава без Starlink", "datasource": DSI, "gridPos": {"x": 10, "y": 17, "w": 7, "h": 7},
     "targets": [{"refId": "A", "datasource": DSI, "type": "json", "source": "url", "parser": "backend", "format": "table",
                  "url": "http://127.0.0.1/soc/elcome-live.json", "url_options": {"method": "GET", "data": ""}, "root_selector": "nonet",
                  "filters": [], "computed_columns": [], "columns": [{"selector": "ship", "text": "Кораб", "type": "string"}, {"selector": "cname", "text": "Държава", "type": "string"}]}],
     "fieldConfig": {"defaults": {"custom": {"align": "left", "cellOptions": {"type": "auto"}}, "noValue": "Няма – всички са с покритие ✅"}, "overrides": [
         {"matcher": {"id": "byName", "options": "Държава"}, "properties": [{"id": "custom.align", "value": "right"}, {"id": "custom.cellOptions", "value": {"type": "color-text"}}, {"id": "color", "value": {"mode": "fixed", "fixedColor": "#F2495C"}}]}]},
     "options": {"showHeader": False, "cellHeight": "sm", "footer": {"show": False}},
     "transformations": [{"id": "organize", "options": {"indexByName": {"Кораб": 0, "Държава": 1}}}]})
add({"type": "table", "title": "⚠ С предупреждения", "datasource": DSI, "gridPos": {"x": 17, "y": 7, "w": 7, "h": 17},
     "targets": [{"refId": "A", "datasource": DSI, "type": "json", "source": "url", "parser": "backend", "format": "table",
                  "url": "http://127.0.0.1/soc/elcome-live.json", "url_options": {"method": "GET", "data": ""}, "root_selector": "ship_alerts",
                  "filters": [], "computed_columns": [], "columns": [{"selector": "ship", "text": "Кораб", "type": "string"}, {"selector": "alerts", "text": "Какво", "type": "string"}]}],
     "fieldConfig": {"defaults": {"custom": {"align": "left", "cellOptions": {"type": "auto", "wrapText": True}}}, "overrides": [
         {"matcher": {"id": "byName", "options": "Кораб"}, "properties": [{"id": "custom.width", "value": 120}]},
         {"matcher": {"id": "byName", "options": "Какво"}, "properties": [{"id": "custom.cellOptions", "value": {"type": "color-text", "wrapText": True}}, {"id": "color", "value": {"mode": "fixed", "fixedColor": "#FF9830"}}]}]},
     "options": {"showHeader": False, "cellHeight": "sm", "footer": {"show": False}}, "transformations": []})
dash = {"__inputs": [{"name": "DS_ZABBIX", "label": "Zabbix", "type": "datasource", "pluginId": "alexanderzobnin-zabbix-datasource", "pluginName": "Zabbix"}],
        "title": "SOC Monitor – Starlink флот", "uid": "soc-starlink", "tags": ["soc", "starlink", "elcome"],
        "timezone": "browser", "editable": True, "refresh": "1m", "time": {"from": "now-6h", "to": "now"},
        "schemaVersion": 39, "version": 3, "panels": P, "templating": {"list": []}, "annotations": {"list": []}}
json.dump(dash, open("soc-starlink.json", "w"), ensure_ascii=False, indent=1)
print(len(P), "panels", max(p['gridPos']['y']+p['gridPos']['h'] for p in P))
