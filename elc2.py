import json
DSI = {"type": "yesoreyeram-infinity-datasource", "uid": "soc-infinity"}
URL = "http://127.0.0.1/soc/elcome-live.json"
P = []
def add(p): p["id"] = len(P) + 1; P.append(p)
def inf(root, cols, ref="A"):
    return {"refId": ref, "datasource": DSI, "type": "json", "source": "url", "parser": "backend", "format": "table",
            "url": URL, "url_options": {"method": "GET", "data": ""}, "root_selector": root, "filters": [], "computed_columns": [],
            "columns": [{"selector": s, "text": t, "type": ty} for s, t, ty in cols]}
def pnl(t, title, x, y, w, h, tg, fc, op, tf=None):
    return {"type": t, "title": title, "datasource": DSI, "gridPos": {"x": x, "y": y, "w": w, "h": h}, "targets": tg,
            "fieldConfig": fc, "options": op, "transformations": tf or []}
def th(*steps): return {"mode": "absolute", "steps": [{"color": c, "value": v} for c, v in steps]}
def col(name, unit=None, width=None, steps=None, dec=None, align="right"):
    pr = [{"id": "custom.align", "value": align}]
    if unit: pr.append({"id": "unit", "value": unit})
    if dec is not None: pr.append({"id": "decimals", "value": dec})
    if width: pr.append({"id": "custom.width", "value": width})
    if steps:
        pr += [{"id": "custom.cellOptions", "value": {"type": "color-text"}}, {"id": "color", "value": {"mode": "thresholds"}}, {"id": "thresholds", "value": th(*steps)}]
    return {"matcher": {"id": "byName", "options": name}, "properties": pr}
def table(title, x, y, w, h, root, cols, overrides, header=True):
    fc = {"defaults": {"custom": {"align": "auto", "cellOptions": {"type": "auto"}}, "color": {"mode": "fixed", "fixedColor": "#D8D9DA"}}, "overrides": overrides}
    tf = [{"id": "organize", "options": {"indexByName": {t: i for i, (_, t, _) in enumerate(cols)}}}]
    add(pnl("table", title, x, y, w, h, [inf(root, cols)], fc, {"showHeader": header, "cellHeight": "sm", "footer": {"show": False}}, tf))
G, Y, R, GR = "#73BF69", "#FADE2A", "#F2495C", "#6E7178"

# 1. Карта
add(pnl("geomap", "🗺 Флот – приблизителни позиции (±10 км)", 0, 0, 14, 16,
        [inf("map", [("ship", "ship", "string"), ("lat", "lat", "number"), ("lon", "lon", "number"), ("on", "on", "number"), ("status", "status", "string")])],
        {"defaults": {"color": {"mode": "thresholds"}, "thresholds": th((R, None), (G, 1))}, "overrides": []},
        {"view": {"id": "fit", "allLayers": True, "padding": 8, "lat": 41, "lon": 29, "zoom": 5},
         "controls": {"showZoom": False, "mouseWheelZoom": False, "showAttribution": False},
         "basemap": {"type": "default", "name": "Карта", "config": {}},
         "tooltip": {"mode": "details"},
         "layers": [{"type": "markers", "name": "Кораби", "tooltip": True,
                     "location": {"mode": "coords", "latitude": "lat", "longitude": "lon"},
                     "config": {"showLegend": False,
                                "style": {"size": {"fixed": 4}, "opacity": 0.9, "symbol": {"mode": "fixed", "fixed": "img/icons/marker/circle.svg"},
                                          "color": {"field": "on", "fixed": G},
                                          "text": {"mode": "field", "field": "ship", "fixed": ""},
                                          "textConfig": {"fontSize": 9, "offsetY": -6, "textAlign": "center", "textBaseline": "bottom"}}}}]}))

# 2. Предупреждения по вид
add(pnl("bargauge", "⚠ Предупреждения по вид (брой кораби)", 14, 0, 10, 7,
        [inf("alerts", [("type", "Вид", "string"), ("n", "Брой", "number")])],
        {"defaults": {"min": 0, "decimals": 0, "color": {"mode": "fixed", "fixedColor": "#FF9830"}}, "overrides": []},
        {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "/^Брой$/", "values": True}, "orientation": "horizontal", "displayMode": "basic",
         "valueMode": "color", "namePlacement": "left", "showUnfilled": True, "sizing": "auto", "maxVizHeight": 24, "text": {"titleSize": 13, "valueSize": 15}}))

# 3. Прогноза
table("📈 Прогноза до края на цикъла (≥90% от квотата)", 14, 7, 10, 9, "forecast",
      [("ship", "Кораб", "string"), ("gb", "Сега", "number"), ("fc_gb", "Прогноза", "number"), ("limit", "Квота", "number"), ("fc_pct", "%", "number")],
      [col("Кораб", align="left"), col("Сега", "suffix: GB", 80, dec=0), col("Прогноза", "suffix: GB", 90, dec=0), col("Квота", "suffix: GB", 80, dec=0),
       col("%", "percent", 70, [(Y, None), ("#FF9830", 100), (R, 130)], 0)])

# 4. Най-лоша връзка
table("📶 Най-слаба връзка (онлайн кораби)", 0, 16, 9, 8, "quality",
      [("ship", "Кораб", "string"), ("signal", "Сигнал", "number"), ("drop", "Загуба", "number"), ("obstr", "Препятствия", "number")],
      [col("Кораб", align="left"), col("Сигнал", "percentunit", 75, [(R, None), (Y, 0.5), (G, 0.9)], 0),
       col("Загуба", "percentunit", 75, [(G, None), (Y, 0.02), (R, 0.1)], 1), col("Препятствия", "percent", 100, [(G, None), (Y, 1), (R, 5)], 2)])

# 5. Скоро рестартирани
table("🔄 Последно рестартирани", 9, 16, 5, 8, "restarts",
      [("ship", "Кораб", "string"), ("uptime", "Работи от", "number")],
      [col("Кораб", align="left"), col("Работи от", "dtdurations", 95, [(R, None), (Y, 3600), (G, 86400)])], header=False)

# 6. Дневно потребление
add(pnl("barchart", "📅 Дневно потребление на флота (GB)", 14, 16, 10, 8,
        [inf("daily", [("day", "Ден", "string"), ("gb", "GB", "number")])],
        {"defaults": {"unit": "suffix: GB", "decimals": 0, "color": {"mode": "fixed", "fixedColor": "#5794F2"},
                      "custom": {"fillOpacity": 80, "lineWidth": 0, "axisPlacement": "auto", "axisSoftMin": 0}}, "overrides": []},
        {"xField": "Ден", "orientation": "vertical", "barWidth": 0.8, "groupWidth": 0.7, "showValue": "never", "stacking": "none",
         "legend": {"showLegend": False, "displayMode": "list", "placement": "bottom", "calcs": []}, "tooltip": {"mode": "single", "sort": "none"},
         "xTickLabelRotation": 0, "xTickLabelSpacing": 60}))

dash = {"title": "SOC Monitor – Starlink карта и качество", "uid": "soc-starlink2", "tags": ["soc", "starlink", "elcome"],
        "timezone": "browser", "editable": True, "refresh": "1m", "time": {"from": "now-6h", "to": "now"},
        "schemaVersion": 39, "version": 2, "panels": P, "templating": {"list": []}, "annotations": {"list": []}}
json.dump(dash, open("soc-starlink-map.json", "w"), ensure_ascii=False, indent=1)
print(len(P), "panels", max(p['gridPos']['y'] + p['gridPos']['h'] for p in P))
