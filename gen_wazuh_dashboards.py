import json
IDX = "wazuh-alerts-*"
objs = []

def ssj(query="", with_index=True):
    d = {"query": {"query": query, "language": "kuery"}, "filter": []}
    if with_index:
        d["indexRefName"] = "kibanaSavedObjectMeta.searchSourceJSON.index"
    return json.dumps(d)

def vis(id_, title, vis_state, query="", ui=None):
    vis_state = dict(vis_state, title=title)
    objs.append({
        "id": id_, "type": "visualization",
        "attributes": {
            "title": title, "description": "", "version": 1,
            "uiStateJSON": json.dumps(ui or {}),
            "visState": json.dumps(vis_state),
            "kibanaSavedObjectMeta": {"searchSourceJSON": ssj(query)},
        },
        "references": [{"id": IDX, "name": "kibanaSavedObjectMeta.searchSourceJSON.index", "type": "index-pattern"}],
        "migrationVersion": {"visualization": "7.10.0"},
    })

def metric(id_, title, label, query="", agg=None, danger=False, font=48):
    aggs = [agg or {"id": "1", "enabled": True, "type": "count", "schema": "metric", "params": {"customLabel": label}}]
    params = {"addTooltip": True, "addLegend": False, "type": "metric",
              "metric": {"percentageMode": False, "useRanges": False, "colorSchema": "Green to Red",
                         "metricColorMode": "None", "colorsRange": [{"from": 0, "to": 10000}],
                         "labels": {"show": True}, "invertColors": False,
                         "style": {"bgFill": "#000", "bgColor": False, "labelColor": False, "subText": "", "fontSize": font}}}
    if danger:  # зелено при 0, червено фон при >0
        params["metric"].update({"useRanges": True, "metricColorMode": "Background",
                                 "colorsRange": [{"from": 0, "to": 1}, {"from": 1, "to": 1000000}]})
    vis(id_, title, {"type": "metric", "aggs": aggs, "params": params}, query)

# ---- Row 1: KPI tiles
metric("soc-tv-total", "SOC · Total alerts", "Alerts (24h)")
metric("soc-tv-crit", "SOC · Critical & High", "Critical / High", "rule.level >= 12", danger=True)
metric("soc-tv-med", "SOC · Medium", "Medium (7-11)", "rule.level >= 7 and rule.level <= 11")
metric("soc-tv-auth", "SOC · Auth failures", "Failed logins",
       "rule.groups : \"authentication_failed\" or rule.groups : \"authentication_failures\" or rule.groups : \"invalid_login\"")
metric("soc-tv-ips", "SOC · Unique source IPs", "Unique source IPs",
       agg={"id": "1", "enabled": True, "type": "cardinality", "schema": "metric",
            "params": {"field": "data.srcip", "customLabel": "Unique source IPs"}})

# ---- Row 2: timeline by severity
sev_ranges = [{"from": 0, "to": 7}, {"from": 7, "to": 12}, {"from": 12, "to": 15}, {"from": 15, "to": 100}]
area = {
    "type": "area",
    "aggs": [
        {"id": "1", "enabled": True, "type": "count", "schema": "metric", "params": {"customLabel": "Alerts"}},
        {"id": "2", "enabled": True, "type": "date_histogram", "schema": "segment",
         "params": {"field": "timestamp", "useNormalizedOpenSearchInterval": True, "scaleMetricValues": False,
                    "interval": "auto", "drop_partials": False, "min_doc_count": 1, "extended_bounds": {},
                    "customLabel": " "}},
        {"id": "3", "enabled": True, "type": "filters", "schema": "group",
         "params": {"filters": [
             {"input": {"query": "rule.level < 7", "language": "kuery"}, "label": "Low"},
             {"input": {"query": "rule.level >= 7 and rule.level < 12", "language": "kuery"}, "label": "Medium"},
             {"input": {"query": "rule.level >= 12 and rule.level < 15", "language": "kuery"}, "label": "High"},
             {"input": {"query": "rule.level >= 15", "language": "kuery"}, "label": "Critical"}]}},
    ],
    "params": {
        "type": "area", "grid": {"categoryLines": False, "valueAxis": "ValueAxis-1"},
        "categoryAxes": [{"id": "CategoryAxis-1", "type": "category", "position": "bottom", "show": True,
                          "style": {}, "scale": {"type": "linear"}, "labels": {"show": True, "filter": True, "truncate": 100},
                          "title": {}}],
        "valueAxes": [{"id": "ValueAxis-1", "name": "LeftAxis-1", "type": "value", "position": "left", "show": True,
                       "style": {}, "scale": {"type": "linear", "mode": "normal"},
                       "labels": {"show": True, "rotate": 0, "filter": False, "truncate": 100}, "title": {"text": ""}}],
        "seriesParams": [{"show": True, "type": "area", "mode": "stacked", "data": {"label": "Alerts", "id": "1"},
                          "drawLinesBetweenPoints": True, "lineWidth": 2, "showCircles": False,
                          "interpolate": "linear", "valueAxis": "ValueAxis-1"}],
        "addTooltip": True, "addLegend": True, "legendPosition": "top", "times": [], "addTimeMarker": True,
        "thresholdLine": {"show": False, "value": 10, "width": 1, "style": "full", "color": "#E7664C"},
        "labels": {},
    },
}
vis("soc-tv-timeline", "SOC · Alerts timeline by severity", area,
    ui={"vis": {"colors": {"Low": "#54B399", "Medium": "#D6BF57", "High": "#E7664C", "Critical": "#BD271E"}}})

def pie(id_, title, field, size=8):
    vis(id_, title, {
        "type": "pie",
        "aggs": [{"id": "1", "enabled": True, "type": "count", "schema": "metric", "params": {}},
                 {"id": "2", "enabled": True, "type": "terms", "schema": "segment",
                  "params": {"field": field, "orderBy": "1", "order": "desc", "size": size,
                             "otherBucket": True, "otherBucketLabel": "Other", "missingBucket": False,
                             "missingBucketLabel": "Missing"}}],
        "params": {"type": "pie", "addTooltip": True, "addLegend": True, "legendPosition": "right",
                   "isDonut": True, "labels": {"show": False, "values": True, "last_level": True, "truncate": 100}},
    })

pie("soc-tv-agents", "SOC · Alerts by agent", "agent.name")

# ---- Row 3: map, attackers, MITRE
vis("soc-tv-map", "SOC · Attack origins map", {
    "type": "tile_map",
    "aggs": [{"id": "1", "enabled": True, "type": "count", "schema": "metric", "params": {}},
             {"id": "2", "enabled": True, "type": "geohash_grid", "schema": "segment",
              "params": {"field": "GeoLocation.location", "autoPrecision": True, "precision": 2,
                         "useGeocentroid": True, "isFilteredByCollar": True, "mapZoom": 2, "mapCenter": [30, 10]}}],
    "params": {"mapType": "Scaled Circle Markers", "isDesaturated": True, "addTooltip": True,
               "heatClusterSize": 1.5, "legendPosition": "bottomright", "mapZoom": 2, "mapCenter": [30, 10],
               "colorSchema": "Yellow to Red", "wms": {"enabled": False, "options": {"format": "image/png", "transparent": True}}},
}, "GeoLocation.location : *")

def table(id_, title, splits, size=10, query=""):
    aggs = [{"id": "1", "enabled": True, "type": "count", "schema": "metric", "params": {"customLabel": "Hits"}}]
    for n, (field, label) in enumerate(splits, start=2):
        aggs.append({"id": str(n), "enabled": True, "type": "terms", "schema": "bucket",
                     "params": {"field": field, "orderBy": "1", "order": "desc", "size": size,
                                "otherBucket": False, "otherBucketLabel": "Other", "missingBucket": n > 2,
                                "missingBucketLabel": "—", "customLabel": label}})
    vis(id_, title, {"type": "table", "aggs": aggs,
                     "params": {"perPage": size, "showPartialRows": False, "showMetricsAtAllLevels": False,
                                "showTotal": False, "totalFunc": "sum", "percentageCol": ""}}, query)

table("soc-tv-attackers", "SOC · Top source IPs",
      [("data.srcip", "Source IP"), ("GeoLocation.country_name", "Country")], size=8,
      query="data.srcip : *")
table("soc-tv-rules", "SOC · Top rules", [("rule.description", "Rule")], size=8, query="rule.level >= 5")

vis("soc-tv-mitre", "SOC · MITRE ATT&CK tactics", {
    "type": "horizontal_bar",
    "aggs": [{"id": "1", "enabled": True, "type": "count", "schema": "metric", "params": {"customLabel": "Alerts"}},
             {"id": "2", "enabled": True, "type": "terms", "schema": "segment",
              "params": {"field": "rule.mitre.tactic", "orderBy": "1", "order": "desc", "size": 8,
                         "otherBucket": False, "otherBucketLabel": "Other", "missingBucket": False,
                         "missingBucketLabel": "Missing", "customLabel": " "}}],
    "params": {
        "type": "histogram", "grid": {"categoryLines": False},
        "categoryAxes": [{"id": "CategoryAxis-1", "type": "category", "position": "left", "show": True, "style": {},
                          "scale": {"type": "linear"}, "labels": {"show": True, "rotate": 0, "filter": False, "truncate": 200},
                          "title": {}}],
        "valueAxes": [{"id": "ValueAxis-1", "name": "LeftAxis-1", "type": "value", "position": "bottom", "show": True,
                       "style": {}, "scale": {"type": "linear", "mode": "normal"},
                       "labels": {"show": True, "rotate": 0, "filter": True, "truncate": 100}, "title": {"text": ""}}],
        "seriesParams": [{"show": True, "type": "histogram", "mode": "normal", "data": {"label": "Alerts", "id": "1"},
                          "valueAxis": "ValueAxis-1", "drawLinesBetweenPoints": True, "lineWidth": 2, "showCircles": True}],
        "addTooltip": True, "addLegend": False, "legendPosition": "right", "times": [], "addTimeMarker": False,
        "labels": {"show": True}, "thresholdLine": {"show": False, "value": 10, "width": 1, "style": "full", "color": "#E7664C"},
    },
})

# ---- Row 4: live feed (saved search)
objs.append({
    "id": "soc-tv-feed", "type": "search",
    "attributes": {
        "title": "SOC · Live feed (level 7+)", "description": "", "hits": 0, "version": 1,
        "columns": ["agent.name", "rule.level", "rule.description", "data.srcip"],
        "sort": [["timestamp", "desc"]],
        "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps({
            "query": {"query": "rule.level >= 7", "language": "kuery"}, "filter": [], "highlightAll": True,
            "indexRefName": "kibanaSavedObjectMeta.searchSourceJSON.index"})},
    },
    "references": [{"id": IDX, "name": "kibanaSavedObjectMeta.searchSourceJSON.index", "type": "index-pattern"}],
    "migrationVersion": {"search": "7.9.3"},
})

# ---- Dashboard layout (48 cols)
layout = [
    ("soc-tv-total", "visualization", 0, 0, 10, 5),
    ("soc-tv-crit", "visualization", 10, 0, 10, 5),
    ("soc-tv-med", "visualization", 20, 0, 10, 5),
    ("soc-tv-auth", "visualization", 30, 0, 9, 5),
    ("soc-tv-ips", "visualization", 39, 0, 9, 5),
    ("soc-tv-timeline", "visualization", 0, 5, 32, 11),
    ("soc-tv-agents", "visualization", 32, 5, 16, 11),
    ("soc-tv-map", "visualization", 0, 16, 24, 11),
    ("soc-tv-attackers", "visualization", 24, 16, 12, 11),
    ("soc-tv-mitre", "visualization", 36, 16, 12, 11),
    ("soc-tv-feed", "search", 0, 27, 32, 11),
    ("soc-tv-rules", "visualization", 32, 27, 16, 11),
]
panels, refs = [], []
for n, (oid, typ, x, y, w, h) in enumerate(layout):
    panels.append({"version": "2.19.0", "gridData": {"x": x, "y": y, "w": w, "h": h, "i": str(n + 1)},
                   "panelIndex": str(n + 1), "embeddableConfig": {}, "panelRefName": f"panel_{n}"})
    refs.append({"name": f"panel_{n}", "type": typ, "id": oid})

objs.append({
    "id": "soc-tv", "type": "dashboard",
    "attributes": {
        "title": "SOC · SOC", "description": "SOC security operations wall display", "hits": 0, "version": 1,
        "panelsJSON": json.dumps(panels),
        "optionsJSON": json.dumps({"useMargins": True, "hidePanelTitles": False}),
        "timeRestore": True, "timeFrom": "now-24h", "timeTo": "now",
        "refreshInterval": {"pause": False, "value": 30000},
        "kibanaSavedObjectMeta": {"searchSourceJSON": ssj("", with_index=False)},
    },
    "references": refs,
    "migrationVersion": {"dashboard": "7.9.3"},
})

with open("soc-overview.ndjson", "w") as f:
    for o in objs:
        f.write(json.dumps(o, ensure_ascii=False) + "\n")
print(len(objs), "objects")
