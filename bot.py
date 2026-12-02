#!/usr/bin/env python3
# SOC - Telegram бот с бутони (Zabbix + Wazuh + ELCOME)
import json, time, ssl, base64, re, html, urllib.request, urllib.error, datetime as dt

C = json.load(open("/root/soc-bot.conf"))
if not C.get("tg_token"):  # взимаме токена от Wazuh интеграцията
    C["tg_token"] = re.search(r"(\d{6,}:[\w-]{30,})", open("/var/ossec/etc/ossec.conf").read()).group(1)
TG = "https://api.telegram.org/bot" + C["tg_token"] + "/"
CHAT = int(C["chat_id"])
NOSSL = ssl.create_default_context(); NOSSL.check_hostname = False; NOSSL.verify_mode = ssl.CERT_NONE
SEV = {0: "⚪", 1: "🔵", 2: "🟡", 3: "🟠", 4: "🔴", 5: "🟥"}
ROUTERS = {"edge": ("📡 Edge", "Edge"), "radius": ("🔐 RADIUS", "RADIUS"), "gw": ("🌐 GW-Router", "GW-Router")}
KB = {"inline_keyboard": [
    [{"text": "📡 Edge", "callback_data": "edge"}, {"text": "🔐 RADIUS", "callback_data": "radius"}],
    [{"text": "🌐 GW-Router", "callback_data": "gw"}, {"text": "🖥 Proxmox", "callback_data": "pve"}],
    [{"text": "🎫 Zammad", "callback_data": "zammad"}, {"text": "🛡 Wazuh", "callback_data": "wazuh"}],
    [{"text": "🚢 Starlink", "callback_data": "starlink"}, {"text": "📋 Всичко", "callback_data": "all"}]]}
e = lambda s: html.escape(str(s), quote=False)


def http(url, body=None, hdr=None, ctx=None, timeout=30):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, headers=dict({"Content-Type": "application/json"}, **(hdr or {})))
    with urllib.request.urlopen(r, timeout=timeout, context=ctx) as f:
        return json.load(f)


def tg(method, **p):
    try:
        return http(TG + method, p, timeout=70)
    except urllib.error.HTTPError as x:
        return {"ok": False, "error": x.read().decode()[:200]}


# ---------- Zabbix ----------
def zbx(method, params):
    r = http(C["zbx_url"], {"jsonrpc": "2.0", "method": method, "params": params, "id": 1},
             {"Authorization": "Bearer " + C["zbx_token"]})
    if "error" in r:
        raise Exception(r["error"].get("data") or r["error"])
    return r["result"]


def hosts(word):
    return zbx("host.get", {"output": ["hostid", "name"], "search": {"name": word}})


def ago(t):
    s = int(time.time() - int(t))
    if s < 3600: return f"{s // 60}м"
    if s < 86400: return f"{s // 3600}ч {s % 3600 // 60}м"
    return f"{s // 86400}д {s % 86400 // 3600}ч"


def problems(hostids=None, limit=25):
    p = {"output": ["description", "priority", "lastchange"], "selectHosts": ["name"], "filter": {"value": 1},
         "monitored": True, "skipDependent": True, "expandDescription": True,
         "sortfield": ["priority", "lastchange"], "sortorder": "DESC", "limit": limit}
    if hostids is not None:
        p["hostids"] = hostids
    t = zbx("trigger.get", p)
    if not t:
        return "✅ Няма активни проблеми"
    out = []
    for x in t:
        h = x["hosts"][0]["name"] if x.get("hosts") else ""
        out.append(f"{SEV.get(int(x['priority']), '⚪')} {e(x['description'])}\n    <i>{e(h)} · от {ago(x['lastchange'])}</i>")
    return "\n".join(out)


def lastvals(hostid, word):
    return zbx("item.get", {"output": ["name", "lastvalue", "units"], "hostids": [hostid], "search": {"name": word}, "monitored": True})


def dur(sec):
    sec = int(float(sec or 0))
    return f"{sec // 86400}д {sec % 86400 // 3600}ч" if sec >= 86400 else f"{sec // 3600}ч {sec % 3600 // 60}м"


def router(key):
    title, word = ROUTERS[key]
    hs = hosts(word)
    if not hs:
        return f"<b>{title}</b>\nНяма такъв хост в Zabbix"
    h = hs[0]; hid = h["hostid"]
    ping = [i for i in lastvals(hid, "ICMP ping") if i["name"] == "ICMP ping"]
    up = [i for i in lastvals(hid, "ptime") if re.match(r"^(Uptime \(network\)|System uptime|Uptime)$", i["name"])]
    cpu = [float(i["lastvalue"]) for i in lastvals(hid, "CPU utilization") if i["name"].endswith("CPU utilization") and i["lastvalue"] not in ("", None)]
    mem = [i for i in lastvals(hid, "Memory utilization") if i["name"] == "Memory utilization"]
    tmp = [i for i in lastvals(hid, "emperature") if "emperature" in i["name"] and i["lastvalue"] not in ("", None)]
    st = "🟢 онлайн" if ping and ping[0]["lastvalue"] == "1" else ("🔴 НЕ ОТГОВАРЯ" if ping else "❔")
    L = [f"<b>{title}</b> – {e(h['name'])}", st]
    if up: L.append(f"⏱ Работи от: {dur(up[0]['lastvalue'])}")
    if cpu: L.append(f"🧠 CPU: {sum(cpu) / len(cpu):.0f}%")
    if mem: L.append(f"💾 RAM: {float(mem[0]['lastvalue']):.0f}%")
    if tmp: L.append(f"🌡 Темп.: {float(tmp[0]['lastvalue']):.0f}°C")
    L += ["", "<b>Активни проблеми:</b>", problems([hid])]
    return "\n".join(L)


def proxmox():
    hs = hosts("Proxmox")
    if not hs:
        return "<b>🖥 Proxmox</b>\nНяма такъв хост в Zabbix"
    hid = hs[0]["hostid"]
    it = zbx("item.get", {"output": ["name", "lastvalue"], "hostids": [hid], "monitored": True,
                          "search": {"name": ["Uptime", "CPU, usage", "Memory, used", "Memory, total"]}, "searchByAny": True})
    node = {}
    run, stop = [], []
    for i in it:
        m = re.match(r"^(LXC|VM) (.*): Uptime$", i["name"])
        if m:
            (run if float(i["lastvalue"] or 0) > 0 else stop).append(m.group(2).strip("[] "))
        m = re.match(r"^Node \[.*\]: (CPU, usage|Memory, used|Memory, total|Uptime)$", i["name"])
        if m:
            node[m.group(1)] = float(i["lastvalue"] or 0)
    L = ["<b>🖥 Proxmox</b> – " + e(hs[0]["name"])]
    if "CPU, usage" in node:
        c = node["CPU, usage"]; L.append(f"🧠 CPU: {c * 100 if c <= 1 else c:.0f}%")
    if node.get("Memory, total"):
        L.append(f"💾 RAM: {node['Memory, used'] / node['Memory, total'] * 100:.0f}% ({node['Memory, used'] / 2**30:.0f} от {node['Memory, total'] / 2**30:.0f} GB)")
    if "Uptime" in node: L.append(f"⏱ Работи от: {dur(node['Uptime'])}")
    L.append(f"▶️ Работят: {len(run)}   ⏹ Спрени: {len(stop)}")
    if stop: L.append("<i>Спрени: " + e(", ".join(sorted(stop))) + "</i>")
    L += ["", "<b>Активни проблеми:</b>", problems([hid])]
    return "\n".join(L)


# ---------- Wazuh ----------
def wz(body):
    a = base64.b64encode(f"{C['wz_user']}:{C['wz_pass']}".encode()).decode()
    return http(C["wz_url"] + "/wazuh-alerts-*/_search", body, {"Authorization": "Basic " + a}, NOSSL)


def tstr(s):
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00").replace("+0000", "+00:00")).astimezone().strftime("%d.%m %H:%M")
    except Exception:
        return s[:16]


def wazuh():
    r = wz({"size": 0, "query": {"range": {"timestamp": {"gte": "now-24h"}}},
            "aggs": {"lv": {"range": {"field": "rule.level", "ranges": [{"from": 12}, {"from": 7, "to": 12}]}},
                     "top": {"filter": {"range": {"rule.level": {"gte": 7}}},
                             "aggs": {"d": {"terms": {"field": "rule.description", "size": 8}}}},
                     "ip": {"terms": {"field": "data.srcip", "size": 5}}}})
    tot = r["hits"]["total"]["value"]
    b = r["aggregations"]["lv"]["buckets"]
    hi = next((x["doc_count"] for x in b if x.get("from") == 12), 0)
    md = next((x["doc_count"] for x in b if x.get("from") == 7), 0)
    L = ["<b>🛡 Wazuh – последните 24ч</b>", f"Общо: {tot}   🔴 ниво 12+: {hi}   🟠 ниво 7-11: {md}", "", "<b>Най-чести (ниво 7+):</b>"]
    L += [f"• {x['doc_count']}× {e(x['key'])}" for x in r["aggregations"]["top"]["d"]["buckets"]] or ["✅ няма"]
    ips = r["aggregations"]["ip"]["buckets"]
    if ips:
        L += ["", "<b>Топ IP адреси:</b>"] + [f"• <code>{e(x['key'])}</code> – {x['doc_count']}" for x in ips]
    return "\n".join(L)


def zammad():
    r = wz({"size": 10, "sort": [{"timestamp": "desc"}], "_source": ["timestamp", "rule.description", "rule.level", "agent.name"],
            "query": {"bool": {"filter": [{"range": {"timestamp": {"gte": "now-7d"}}}],
                               "should": [{"terms": {"rule.id": ["100200", "100201", "100202"]}},
                                          {"wildcard": {"agent.name": {"value": "*zammad*", "case_insensitive": True}}}],
                               "minimum_should_match": 1}}})
    hits = r["hits"]["hits"]
    L = ["<b>🎫 Zammad – последни 10 събития (7 дни)</b>"]
    if not hits:
        L.append("✅ Няма събития")
    for h in hits:
        s = h["_source"]; lv = s.get("rule", {}).get("level", 0)
        L.append(f"{'🔴' if lv >= 12 else '🟠' if lv >= 7 else '🔵'} {tstr(s['timestamp'])} – {e(s.get('rule', {}).get('description', ''))}")
    return "\n".join(L)


# ---------- ELCOME ----------
def starlink():
    d = http(C["elc_url"])
    sh = d["ships"]
    on = sum(1 for s in sh if s["on"])
    off = [s["ship"] for s in sh if not s["on"]]
    over = sorted([s for s in sh if (s.get("pct") or 0) >= 100], key=lambda s: -s["pct"])
    L = [f"<b>🚢 Starlink флот</b> (обновено {e(d.get('updated', ''))})",
         f"🟢 Онлайн: {on}   🔴 Офлайн: {len(off)}   📅 До края на цикъла: {d.get('days_left')} дни"]
    if off: L += ["", "<b>Офлайн:</b> " + e(", ".join(off[:25])) + (" ..." if len(off) > 25 else "")]
    if d.get("nonet"):
        L += ["", "<b>🚫 В държава без Starlink:</b>"] + [f"• {e(x['ship'])} – {e(x['cname'])}" for x in d["nonet"]]
    if over:
        L += ["", f"<b>📈 Над квотата ({len(over)}):</b>"] + [f"• {e(s['ship'])} – {s['pct']}% ({s['gb']:.0f}/{s['limit']:.0f} GB)" for s in over[:10]]
    if d.get("alerts"):
        L += ["", "<b>⚠ Предупреждения:</b>"] + [f"• {e(a['type'])} – {a['n']}" for a in d["alerts"]]
    return "\n".join(L)


def everything():
    L = ["<b>📋 Всички активни проблеми (Zabbix)</b>", problems(None, 30)]
    try:
        d = http(C["elc_url"])
        L += ["", f"🚢 Starlink офлайн: {sum(1 for s in d['ships'] if not s['on'])}, над квота: {sum(1 for s in d['ships'] if (s.get('pct') or 0) >= 100)}"]
    except Exception:
        pass
    try:
        r = wz({"size": 0, "query": {"bool": {"filter": [{"range": {"timestamp": {"gte": "now-24h"}}}, {"range": {"rule.level": {"gte": 12}}}]}}})
        L.append(f"🛡 Wazuh ниво 12+ за 24ч: {r['hits']['total']['value']}")
    except Exception:
        pass
    return "\n".join(L)


ACT = {"pve": proxmox, "zammad": zammad, "wazuh": wazuh, "starlink": starlink, "all": everything}


def answer(key):
    try:
        t = router(key) if key in ROUTERS else ACT[key]()
    except Exception as x:
        t = f"⚠️ Грешка при {e(key)}: {e(str(x)[:300])}"
    t += f"\n\n<i>🕒 {dt.datetime.now().strftime('%d.%m %H:%M:%S')}</i>"
    return t[:4000]


MENU = "<b>SOC</b> – избери какво да проверя 👇"
LBL = {"📡 Edge": "edge", "🔐 RADIUS": "radius", "🌐 GW-Router": "gw", "🖥 Proxmox": "pve",
       "🎫 Zammad": "zammad", "🛡 Wazuh": "wazuh", "🚢 Starlink": "starlink", "📋 Всичко": "all"}
RK = {"keyboard": [[{"text": k} for k in list(LBL)[i:i + 2]] for i in range(0, 8, 2)],
      "is_persistent": True, "resize_keyboard": True}
KEEP = int(C.get("keep_seconds", 600))   # след колко секунди да се трие отговорът (0 = не трий)
todel = []                               # (кога, message_id)
off = 0
print("SOC бот стартира", tg("getMe").get("result", {}).get("username"), flush=True)
while True:
    try:
        now = time.time()
        for t, mid in [d for d in todel if d[0] <= now]:
            tg("deleteMessage", chat_id=CHAT, message_id=mid); todel.remove((t, mid))
        u = tg("getUpdates", offset=off, timeout=20, allowed_updates=["message", "callback_query"])
        for x in u.get("result", []):
            off = x["update_id"] + 1
            if "message" in x:
                m = x["message"]
                if m["chat"]["id"] != CHAT:
                    continue
                txt = (m.get("text") or "").strip()
                cmd = txt.split("@")[0].lower()
                if txt in LBL:
                    tg("deleteMessage", chat_id=CHAT, message_id=m["message_id"])
                    r = tg("sendMessage", chat_id=CHAT, text=answer(LBL[txt]), parse_mode="HTML", disable_web_page_preview=True)
                    if KEEP and r.get("ok"):
                        todel.append((time.time() + KEEP, r["result"]["message_id"]))
                elif cmd == "/panel":
                    tg("sendMessage", chat_id=CHAT, text="⌨️ Панелът с бутони е включен – стои долу, до полето за писане.", reply_markup=RK)
                elif cmd == "/nopanel":
                    tg("sendMessage", chat_id=CHAT, text="Панелът е скрит.", reply_markup={"remove_keyboard": True})
                elif cmd in ("/menu", "/start", "/status"):
                    tg("sendMessage", chat_id=CHAT, text=MENU, parse_mode="HTML", reply_markup=KB)
            elif "callback_query" in x:
                q = x["callback_query"]; m = q.get("message") or {}
                if m.get("chat", {}).get("id") != CHAT:
                    tg("answerCallbackQuery", callback_query_id=q["id"], text="Нямаш достъп"); continue
                tg("answerCallbackQuery", callback_query_id=q["id"], text="⏳ Проверявам...")
                tg("editMessageText", chat_id=CHAT, message_id=m["message_id"], text=answer(q.get("data", "")),
                   parse_mode="HTML", reply_markup=KB, disable_web_page_preview=True)
    except Exception as x:
        print("грешка:", x, flush=True)
        time.sleep(5)
