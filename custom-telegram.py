#!/var/ossec/venv/bin/python
# Wazuh -> Telegram integration (SOC bot)
# Token се взима от <hook_url> в ossec.conf -> има само едно място за смяна.

import fcntl
import ipaddress
import json
import os
import re
import sys
import time
from datetime import datetime

import requests

# ===== Настройки =====
CHAT_ID = "-1000000000000"
BOT_TOKEN_FALLBACK = ""                      # ползва се само ако hook_url липсва
DASHBOARD_URL = "https://wazuh.example.lan/app/threat-hunting"
EXCLUDED_RULES = ["19004", "19007"]          # SCA препоръки - само в дашборда
THROTTLE_SECONDS = 120                       # еднакъв alert (правило+агент+IP) -> 1 съобщение на 2 мин.
THROTTLE_BYPASS_LEVEL = 10                   # от това ниво нагоре винаги се праща
THROTTLE_FILE = "/tmp/wazuh-telegram-throttle.json"
MAX_LOG_CHARS = 0                            # 0 = без лог в съобщението
GEO_ENABLED = True
GEO_DB_PATHS = [                             # офлайн база (ако има maxminddb модул)
    "/usr/share/wazuh-indexer/modules/ingest-geoip/GeoLite2-City.mmdb",
    "/var/lib/GeoIP/GeoLite2-City.mmdb",
]
GEO_CACHE_FILE = "/tmp/wazuh-telegram-geo.json"
GEO_CACHE_SECONDS = 86400

SEVERITY = [  # (мин. ниво, иконка, етикет) - като в дашборда
    (15, "🔴", "КРИТИЧНО"),
    (12, "🟠", "ВИСОКО"),
    (7, "🟡", "СРЕДНО"),
    (0, "🟢", "НИСКО"),
]

# Преводи на правилата (по rule.id). Ако го няма тук -> оригиналното описание на английски.
RULE_BG = {
    # Наши правила
    "100200": "Zammad helpdesk: неуспешен опит за вход",
    "100201": "Zammad helpdesk: brute force атака по входа (5+ грешни опита за 2 мин.)",
    "100202": "🚨 Zammad helpdesk: brute force атака ОТ ИНТЕРНЕТ (външен IP)",
    # Proxmox
    "87201": "Proxmox: неуспешен вход",
    "87203": "Proxmox: успешен вход",
    # SSH
    "5710": "SSH: опит за вход с несъществуващ потребител",
    "5712": "SSH: brute force с несъществуващи потребители",
    "5715": "SSH: успешен вход",
    "5716": "SSH: неуспешна автентикация",
    "5720": "SSH: многократни неуспешни опити за вход",
    "5760": "SSH: грешна парола",
    "5763": "SSH: brute force атака (многократни грешни пароли)",
    # PAM / sudo / системни
    "5501": "Отворена сесия за вход",
    "5502": "Затворена сесия за вход",
    "5503": "Неуспешен вход в системата",
    "5551": "Многократни неуспешни входове в системата",
    "5401": "Три неуспешни опита за sudo",
    "5402": "Изпълнена команда със sudo (root права)",
    "2501": "Неуспешна автентикация (syslog)",
    "2502": "Потребител сгреши паролата повече от веднъж",
    "40111": "Многократни неуспешни автентикации",
    "5104": "Мрежов интерфейс в promiscuous режим (възможно подслушване)",
    "533": "Променени слушащи мрежови портове",
    "52002": "AppArmor: блокирано действие",
    # Уеб
    "31101": "Уеб сървър: отказана заявка – най-често бот, който търси слаби места",
    "31103": "Уеб атака: опит за SQL injection",
    "31104": "Уеб атака: често срещан шаблон на атака",
    "31105": "Уеб атака: опит за XSS",
    "31106": "Уеб атака: шаблон на атака с успешен отговор",
    "31120": "Уеб сървър: вътрешна грешка (5xx)",
    "31151": "Уеб: сканиране на сайта – много отказани заявки от един IP",
    # Wazuh / интегритет
    "503": "Wazuh агентът е стартиран",
    "504": "Wazuh агентът е изключен",
    "506": "Wazuh агентът е спрян",
    "510": "Rootcheck: открита аномалия в хоста",
    "550": "Контрол на целостта: променен файл",
    "553": "Контрол на целостта: изтрит файл",
    "554": "Контрол на целостта: добавен файл",
    # Уязвимости
    "23503": "Открита уязвимост (ниска)",
    "23504": "Открита уязвимост (средна)",
    "23505": "Открита уязвимост (висока)",
    "23506": "Открита уязвимост (критична)",
}

DEVICE_NAMES = {  # IP на устройство, което праща syslog -> име
    "192.168.10.1": "GW-Router (MikroTik)",
}

AGENT_NAMES = {  # име на агента -> по-разбираемо описание
    "zammad": "Zammad helpdesk (helpdesk.example.com)",
    "pve-01": "Proxmox хост (pve-01)",
    "wazuh": "Wazuh сървър",
}

HTTP_BG = {
    "400": "лоша заявка", "401": "грешно име/парола", "403": "забранен достъп",
    "404": "няма такава страница", "405": "непозволен метод", "408": "изтекло време",
    "429": "твърде много заявки", "500": "вътрешна грешка", "502": "лош шлюз",
    "503": "услугата е недостъпна",
}

MITRE_BG = {
    "T1046": "Сканиране на мрежови услуги",
    "T1498": "DoS атака по мрежата",
    "T1562.004": "Промяна на защитната стена",
    "T1110": "Налучкване на пароли (Brute Force)",
    "T1078": "Използване на валидни акаунти",
    "T1021": "Отдалечени услуги",
    "T1190": "Атака срещу публично приложение",
    "T1548.003": "Злоупотреба със sudo",
    "T1098": "Промяна на акаунт",
    "T1110.001": "Налучкване на пароли",
}


def esc(text):
    """Escape за Telegram MarkdownV2 (обикновен текст)."""
    return re.sub(r"([_*\[\]()~`>#+\-=|{}.!\\])", r"\\\1", str(text))


def esc_code(text):
    """Escape вътре в `code` / ```pre``` блок."""
    return str(text).replace("\\", "\\\\").replace("`", "\\`")


def get_token():
    for arg in sys.argv[2:]:
        m = re.search(r"api\.telegram\.org/bot([^/]+)/", arg or "")
        if m:
            return m.group(1)
    return BOT_TOKEN_FALLBACK


def clean_ip(ip):
    return ip[7:] if isinstance(ip, str) and ip.startswith("::ffff:") else ip


def fmt_time(raw):
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.strptime(raw, fmt).strftime("%d.%m.%Y %H:%M:%S")
        except (TypeError, ValueError):
            pass
    return raw or "?"


def flag(cc):
    if not cc or len(cc) != 2 or not cc.isalpha():
        return ""
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in cc.upper())


def _geo_offline(ip):
    try:
        import maxminddb
    except ImportError:
        return None
    for path in GEO_DB_PATHS:
        if os.path.exists(path):
            try:
                with maxminddb.open_database(path) as db:
                    r = db.get(ip) or {}
                name = lambda k: (r.get(k, {}).get("names", {}) or {}).get("en", "")
                subs = r.get("subdivisions") or [{}]
                return {
                    "city": name("city"),
                    "region": (subs[0].get("names", {}) or {}).get("en", ""),
                    "country": name("country"),
                    "cc": r.get("country", {}).get("iso_code", ""),
                    "isp": "",
                }
            except Exception:
                return None
    return None


def _geo_online(ip):
    try:
        r = requests.get(
            f"http://ip-api.com/json/{ip}",
            params={"fields": "status,country,countryCode,regionName,city,isp,org"},
            timeout=4,
        ).json()
        if r.get("status") != "success":
            return None
        return {"city": r.get("city", ""), "region": r.get("regionName", ""),
                "country": r.get("country", ""), "cc": r.get("countryCode", ""),
                "isp": r.get("isp") or r.get("org", "")}
    except Exception:
        return None


def geolocate(ip):
    """Връща (местоположение, ISP) като текст или (None, None)."""
    if not GEO_ENABLED or not ip:
        return None, None
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return None, None
    if addr.is_loopback:
        return "🏠 Локален хост", None
    if addr.is_private or addr.is_link_local:
        return "🏠 Локална мрежа / ZeroTier", None

    cache = {}
    try:
        with open(GEO_CACHE_FILE) as f:
            cache = json.load(f)
    except (OSError, ValueError):
        pass
    entry = cache.get(ip)
    if not entry or time.time() - entry.get("t", 0) > GEO_CACHE_SECONDS:
        info = _geo_offline(ip) or _geo_online(ip)
        if not info:
            return None, None
        entry = {"t": time.time(), **info}
        cache[ip] = entry
        try:
            with open(GEO_CACHE_FILE, "w") as f:
                json.dump(cache, f)
        except OSError:
            pass

    place = ", ".join(x for x in (entry.get("city"), entry.get("region"), entry.get("country")) if x)
    place = (flag(entry.get("cc")) + " " + place).strip()
    return place or None, entry.get("isp") or None


def severity(level):
    for lvl, icon, label in SEVERITY:
        if level >= lvl:
            return icon, label
    return "⚪", "INFO"


def throttled(key, level):
    """True ако същият alert е пратен преди по-малко от THROTTLE_SECONDS."""
    if level >= THROTTLE_BYPASS_LEVEL or THROTTLE_SECONDS <= 0:
        return False
    try:
        with open(THROTTLE_FILE, "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            try:
                state = json.loads(f.read() or "{}")
            except ValueError:
                state = {}
            now = time.time()
            state = {k: t for k, t in state.items() if now - t < THROTTLE_SECONDS}
            if key in state:
                return True
            state[key] = now
            f.seek(0)
            f.truncate()
            f.write(json.dumps(state))
        try:
            os.chmod(THROTTLE_FILE, 0o660)
        except OSError:
            pass
    except OSError:
        return False
    return False


def build_message(alert):
    rule = alert.get("rule", {})
    data = alert.get("data", {})
    agent = alert.get("agent", {})

    level = int(rule.get("level", 0) or 0)
    icon, label = severity(level)

    user = data.get("srcuser") or data.get("dstuser") or data.get("user")
    srcip = clean_ip(data.get("srcip"))
    srcport = data.get("srcport")
    agent_txt = AGENT_NAMES.get(agent.get("name", "?"), agent.get("name", "?"))
    if agent.get("ip"):
        agent_txt += f" ({agent['ip']})"
    agent_label = "🖥 *Агент:*"
    loc = str(alert.get("location", ""))
    try:
        ipaddress.ip_address(loc)
        is_syslog = True
    except ValueError:
        is_syslog = False
    if is_syslog:  # дошло по syslog от мрежово устройство (MikroTik и др.)
        host = (alert.get("predecoder") or {}).get("hostname")
        name = DEVICE_NAMES.get(loc) or host
        agent_txt = f"{name} ({loc})" if name else loc
        agent_label = "📡 *Устройство:*"

    lines = [
        f"{icon} *{esc(label)} • Ниво {level}*",
        f"*{esc(RULE_BG.get(str(rule.get('id')), rule.get('description', 'Без описание')))}*",
        "",
        f"{agent_label} {esc(agent_txt)}",
        f"🕒 *Време:* `{esc_code(fmt_time(alert.get('timestamp')))}`",
    ]
    if user:
        lines.append(f"👤 *Потребител:* `{esc_code(user)}`")
    if srcip:
        src = srcip + (f":{srcport}" if srcport else "")
        lines.append(f"🌐 *Източник:* `{esc_code(src)}`")
        place, isp = geolocate(srcip)
        if place:
            lines.append(f"📍 *Локация:* {esc(place)}")
        if isp:
            lines.append(f"🏢 *Доставчик:* {esc(isp)}")

    if data.get("url"):
        method = data.get("protocol", "")
        method = method if method.isalpha() and method.isupper() and len(method) <= 7 else ""
        url = data["url"][:200]
        code = str(data.get("id", ""))
        req = f"{method} {url}".strip()
        lines.append(f"🔗 *Заявка:* `{esc_code(req)}`")
        if code:
            lines.append(f"📄 *Отговор:* {esc(code + (' – ' + HTTP_BG[code] if code in HTTP_BG else ''))}")
    dstip, dstport = data.get("dstip"), data.get("dstport")
    if dstport or dstip:
        lines.append(f"🚪 *Цел:* `{esc_code((dstip or '') + (':' + dstport if dstport else ''))}`")
    if data.get("command"):
        cmd = data["command"]
        lines.append(f"⚙️ *Команда:* `{esc_code(cmd[:300] + (' …' if len(cmd) > 300 else ''))}`")

    rule_txt = f"{rule.get('id', '?')}"
    if rule.get("firedtimes", 0) and int(rule["firedtimes"]) > 1:
        rule_txt += f" (×{rule['firedtimes']})"
    lines.append(f"🆔 *Правило:* `{esc_code(rule_txt)}`")

    mitre = rule.get("mitre", {})
    if mitre.get("id"):
        pairs = [f"{i} {MITRE_BG.get(i, t)}" for i, t in zip(mitre.get("id", []), mitre.get("technique", []))]
        lines.append(f"🎯 *MITRE:* {esc(', '.join(pairs) or ', '.join(mitre['id']))}")

    vuln = alert.get("data", {}).get("vulnerability") or alert.get("vulnerability") or {}
    cve = vuln.get("cve")
    if cve:
        lines += ["", f"🛡 *Уязвимост:* `{esc_code(cve)}`"]
        if vuln.get("title"):
            lines.append(esc(vuln["title"]))
        lines.append(f"[Подробности за CVE]({esc_code('https://cti.wazuh.com/vulnerabilities/cves/' + cve)})")

    full_log = alert.get("full_log")
    if full_log and MAX_LOG_CHARS > 0:
        if len(full_log) > MAX_LOG_CHARS:
            full_log = full_log[:MAX_LOG_CHARS] + " …"
        lines += ["", f"```\n{esc_code(full_log)}\n```"]

    if DASHBOARD_URL:
        lines.append(f"[🔎 Отвори в Wazuh]({esc_code(DASHBOARD_URL)})")

    return "\n".join(lines)[:4000], rule, level, srcip, agent


def send(token, text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "MarkdownV2",
               "disable_web_page_preview": True}
    for attempt in range(3):
        try:
            r = requests.post(url, json=payload, timeout=10)
            if r.status_code == 200:
                return True
            if r.status_code == 400 and "parse" in r.text.lower():
                # резервен вариант: без форматиране
                payload.pop("parse_mode", None)
                payload["text"] = re.sub(r"\\(.)", r"\1", text).replace("```", "")
                continue
            print(f"[ERROR] Telegram response: {r.status_code} - {r.text}")
            return False
        except requests.RequestException as e:
            print(f"[WARN] attempt {attempt + 1}: {e}")
            time.sleep(2)
    return False


def main():
    if len(sys.argv) < 2:
        print("[ERROR] No alert file path provided.")
        sys.exit(1)
    try:
        with open(sys.argv[1]) as f:
            alert = json.load(f)
    except Exception as e:
        print(f"[ERROR] Failed to read alert JSON: {e}")
        sys.exit(1)

    token = get_token()
    if not token:
        print("[ERROR] No bot token (hook_url missing?)")
        sys.exit(1)

    text, rule, level, srcip, agent = build_message(alert)

    if str(rule.get("id")) in EXCLUDED_RULES:
        sys.exit(0)
    key = f"{rule.get('id')}|{agent.get('id')}|{srcip}"
    if throttled(key, level):
        sys.exit(0)

    sys.exit(0 if send(token, text) else 1)


if __name__ == "__main__":
    main()
