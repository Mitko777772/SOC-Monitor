#!/usr/bin/env python3
# SOC - ELCOME FleetView -> /var/www/html/soc/elcome-live.json (за Grafana / Infinity)
import json, time, base64, os, urllib.request, datetime as dt
import h3

B = "https://fleetview.elcome.com/api/public/v2"
MAP = "/var/www/html/soc/elcome-ships.json"
OUT = "/var/www/html/soc/elcome-live.json"
CID, SEC = [l.strip() for l in open("/root/elcome-api.txt")][:2]

AL = {
    "alertActuatorMotorStuck": "Заседнал мотор",
    "alertDataOverageRateLimited": "Над квота – ограничена скорост",
    "alertDisabledAccountDisabled": "Спрян акаунт",
    "alertDisabledBlockedCountry": "Блокирана държава",
    "alertDisabledCellIsDisabled": "Забранена зона",
    "alertDisabledDataUsageExceededQuota": "Спрян – изчерпана квота",
    "alertDisabledMovingTooFast": "Спрян – твърде бързо",
    "alertDisabledNoActiveServiceLine": "Няма активна услуга",
    "alertDisabledNoServiceInOcean": "Няма покритие в океана",
    "alertDisabledRoamRestricted": "Ограничен роуминг",
    "alertDisabledTooFarFromServiceAddress": "Далеч от адреса",
    "alertDisabledUnknownLocation": "Неизвестна позиция",
    "alertDisabledUnsupportedSoftware": "Неподдържан софтуер",
    "alertEthernetSlowLink10": "Бавен кабел 10 Mbps",
    "alertEthernetSlowLink100": "Бавен кабел 100 Mbps",
    "alertHighTimeObstruction": "Препятствия пред антената",
    "alertMastNotVertical": "Мачтата не е вертикална",
    "alertPopChange": "Смяна на PoP",
    "alertPsuOtpThrottling": "Прегряване на захранването",
    "alertSoftwareUpdateRebootPending": "Чака рестарт (ъпдейт)",
    "alertUnableToAlign": "Не може да се насочи",
}

NONET = {"alertDisabledBlockedCountry", "alertDisabledNoServiceInOcean", "alertDisabledRoamRestricted", "alertDisabledCellIsDisabled"}
# държави без Starlink (редактирай при нужда)
NOSL = {"TR", "EG", "IR", "IQ", "SY", "LY", "DZ", "TN", "MA", "LB", "RU", "BY", "CN", "PK", "AF", "KP", "CU", "VE", "SD", "ER", "YE", "SO"}
CN = {"TR": "Турция", "EG": "Египет", "SA": "Саудитска Арабия", "AE": "ОАЕ", "IR": "Иран", "IQ": "Ирак", "SY": "Сирия",
      "LB": "Ливан", "LY": "Либия", "DZ": "Алжир", "MA": "Мароко", "TN": "Тунис", "RU": "Русия", "UA": "Украйна", "GE": "Грузия",
      "CN": "Китай", "IN": "Индия", "PK": "Пакистан", "BD": "Бангладеш", "LK": "Шри Ланка", "QA": "Катар", "KW": "Кувейт",
      "BH": "Бахрейн", "OM": "Оман", "YE": "Йемен", "SD": "Судан", "ER": "Еритрея", "DJ": "Джибути", "SO": "Сомалия",
      "VN": "Виетнам", "TH": "Тайланд", "MM": "Мианмар", "KR": "Южна Корея", "TW": "Тайван", "VE": "Венецуела", "CU": "Куба",
      "NG": "Нигерия", "AO": "Ангола", "ZA": "ЮАР", "SN": "Сенегал", "CM": "Камерун", "GH": "Гана", "CI": "Кот д'Ивоар",
      "BG": "България", "RO": "Румъния", "GR": "Гърция", "IT": "Италия", "ES": "Испания", "FR": "Франция", "NL": "Холандия",
      "BE": "Белгия", "DE": "Германия", "GB": "Великобритания", "PT": "Португалия", "MT": "Малта", "CY": "Кипър", "IL": "Израел",
      "JO": "Йордания", "BR": "Бразилия", "AR": "Аржентина", "CL": "Чили", "PE": "Перу", "MX": "Мексико", "US": "САЩ",
      "ID": "Индонезия", "MY": "Малайзия", "SG": "Сингапур", "PH": "Филипини", "JP": "Япония", "AU": "Австралия"}


def call(path, body=None, tok=None, form=False):
    h, data = {}, None
    if form:
        h["Authorization"] = "Basic " + base64.b64encode(f"{CID}:{SEC}".encode()).decode()
        h["Content-Type"] = "application/x-www-form-urlencoded"
        data = body.encode()
    elif body is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    if tok:
        h["Authorization"] = "Bearer " + tok
    r = urllib.request.Request(B + path, data=data, headers=h, method="POST" if data else "GET")
    with urllib.request.urlopen(r, timeout=60) as f:
        return json.load(f)


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def pos(c):
    try:
        return h3.cell_to_latlng(c) if hasattr(h3, "cell_to_latlng") else h3.h3_to_geo(c)
    except Exception:
        return None


def r1(x, n=1):
    return round(x, n) if isinstance(x, (int, float)) else None


tok = call("/oauth/token", "grant_type=client_credentials", form=True)["access_token"]
lines = json.load(open(MAP))["lines"]
tel = call("/telemetry/query", {"includeUserTerminals": True}, tok)["content"].get("userTerminals") or {}
us = call("/data-usage/query?page=0&limit=250", {"previousBillingCycles": 1, "activeServiceLinesOnly": True}, tok)["content"].get("results") or []
now = time.time()

cur, daily = {}, {}
for r in us:
    sl, cyc = r.get("serviceLineNumber"), r.get("billingCycles") or []
    c = cyc[-1] if cyc else None
    for x in cyc:
        if ts(x["startDate"]) <= now < ts(x["endDate"]):
            c = x
    if c:
        cur[sl] = c
    if sl in lines:
        for x in cyc:
            for d in x.get("dailyDataUsage") or []:
                k = d["date"][:10]
                daily[k] = daily.get(k, 0) + (d.get("priorityGB") or 0) + (d.get("standardGB") or 0)

ships, cnt, cyc_end = [], {}, None
for sl, m in lines.items():
    t = tel.get(m["ut"]) or {}
    age = now - ts(t["timestamp"]) if t.get("timestamp") else None
    on = 1 if age is not None and age <= 600 else 0
    p = pos(t["h3CellId"]) if t.get("h3CellId") else None
    al = t.get("activeAlerts") or []
    if isinstance(al, str):
        al = [x.strip() for x in al.replace("|", ",").split(",") if x.strip()]
    albg = [AL.get(a, a.replace("alert", "")) for a in al]
    for a in albg:
        cnt[a] = cnt.get(a, 0) + 1
    gb, fc, lim = 0.0, None, m.get("limit") or 0
    c = cur.get(sl)
    if c:
        gb = (c.get("totalPriorityGB") or 0) + (c.get("totalStandardGB") or 0)
        if not gb:
            gb = sum((d.get("priorityGB") or 0) + (d.get("standardGB") or 0) for d in c.get("dailyDataUsage") or [])
        s, e = ts(c["startDate"]), ts(c["endDate"])
        cyc_end = cyc_end or e
        fc = gb * (e - s) / max(now - s, 6 * 3600)
    ships.append({
        "ship": m["ship"], "on": on, "status": "Онлайн" if on else "Офлайн",
        "lat": r1(p[0], 4) if p else None, "lon": r1(p[1], 4) if p else None,
        "country": t.get("countryCode") or "", "terr": "терит. води" if t.get("inTerritorialWaters") else "",
        "signal": r1(t.get("signalQuality"), 3), "drop": r1(t.get("popPingDropRateAvg"), 4),
        "obstr": r1(t.get("obstructionPercentTime"), 4), "uptime": t.get("uptimeSeconds"),
        "sw": t.get("softwareVersion") or "", "down": r1(t.get("downlinkThroughputMbps"), 2),
        "up": r1(t.get("uplinkThroughputMbps"), 2), "ping": t.get("popPingLatencyMsAvg"),
        "alerts": " · ".join(albg), "al": len(albg),
        "nonet": 1 if (set(al) & NONET or (t.get("countryCode") or "") in NOSL) else 0, "cname": CN.get(t.get("countryCode") or "", t.get("countryCode") or "?"),
        "gb": round(gb, 1), "limit": lim, "pct": round(gb / lim * 100) if lim else None,
        "fc_gb": round(fc) if fc is not None else None,
        "fc_pct": round(fc / lim * 100) if fc is not None and lim else None,
    })

online = [s for s in ships if s["on"]]
out = {
    "updated": dt.datetime.now().strftime("%d.%m %H:%M"),
    "days_left": round((cyc_end - now) / 86400, 1) if cyc_end else None,
    "ships": ships,
    "map": [s for s in ships if s["lat"] is not None],
    "quality": sorted(online, key=lambda s: (-(s["drop"] or 0), -(s["obstr"] or 0), s["signal"] or 1))[:10],
    "restarts": sorted([s for s in online if s["uptime"] is not None], key=lambda s: s["uptime"])[:10],
    "alerts": sorted([{"type": k, "n": v} for k, v in cnt.items()], key=lambda x: -x["n"]),
    "ship_alerts": sorted([{"ship": s["ship"], "alerts": s["alerts"], "n": s["al"]} for s in ships if s["al"]], key=lambda x: -x["n"]),
    "forecast": sorted([s for s in ships if s["fc_pct"] is not None and s["fc_pct"] >= 90], key=lambda s: -s["fc_pct"])[:12],
    "nonet": sorted([{"ship": s["ship"], "cname": s["cname"], "status": s["status"]} for s in ships if s["nonet"]], key=lambda x: (x["cname"], x["ship"])),
    "daily": [{"day": k[8:10] + "/" + k[5:7], "gb": round(v)} for k, v in sorted(daily.items())][-31:],
}
tmp = OUT + ".tmp"
json.dump(out, open(tmp, "w"), ensure_ascii=False)
os.chmod(tmp, 0o644)
os.replace(tmp, OUT)

ob = [s["obstr"] for s in ships if s["obstr"] is not None]
print(f"{len(ships)} кораба, {len(online)} онлайн, {len(out['map'])} с позиция, {len(out['alerts'])} вида предупреждения, "
      f"{len(out['forecast'])} в прогнозата, {len(out['daily'])} дни, макс. препятствия {max(ob) if ob else '-'}, остават {out['days_left']} дни")
