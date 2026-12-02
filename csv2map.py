#!/usr/bin/env python3
# SOC: ELCOME FleetView export (CSV) -> /var/www/html/soc/elcome-ships.json
import csv, json, re, sys
src = sys.argv[1] if len(sys.argv) > 1 else "/root/fleet-export.csv"
dst = sys.argv[2] if len(sys.argv) > 2 else "/var/www/html/soc/elcome-ships.json"
raw = open(src, "rb").read().decode("utf-8-sig", errors="replace")
lines = {}
for r in csv.DictReader(raw.splitlines()):
    sl = (r.get("Service Line") or "").strip()
    ut = (r.get("Device IDs") or "").split("|")[0].strip()
    if not sl or not ut:
        continue
    name = re.sub(r"\s+", " ", re.sub("�+", " ", r.get("Nickname") or sl)).strip() or sl
    try: lim = float(r.get("Data Limit (GB)") or 0)
    except ValueError: lim = 0
    lines[sl] = {"ship": name, "ut": ut, "limit": lim}
json.dump({"lines": lines}, open(dst, "w"), ensure_ascii=False, indent=0)
print(f"{len(lines)} кораба -> {dst}")
