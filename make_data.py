"""Builds data.json for the Lucky 101 Draw page.

Usage:
  python3 make_data.py data.json spec.json        # set up today's draw(s)
  python3 make_data.py data.json --note "text"    # no draw today; show a message

spec.json:
  {"start": "12:00", "gap_sec": 120,
   "draws": [{"title": "Lucky 101", "date": "DD/MM/YYYY", "range": "text", "names": [{"name": "A", "by": "Submitted By"}, "B"]}, ...]}
  (a name can be a plain string or {"name", "by"}; "by" = who submitted the form)
  All draws spin today, back to back: the first at `start` (IST), each next one
  gap_sec later. Names on each wheel are shuffled; each winner is picked with secrets.randbelow.

Prints one line per draw:  title<TAB>DD/MM/YYYY<TAB>winner<TAB>submitted by
Draws already in data.json from earlier days are moved into "history".
"""
import base64, datetime, json, os, secrets, sys

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def enc(idx, date):
    s = str(idx)
    return base64.b64encode(bytes(ord(c) ^ ord(date[i % len(date)]) for i, c in enumerate(s))).decode()


def dec(w, date):
    return int(bytes(b ^ ord(date[i % len(date)]) for i, b in enumerate(base64.b64decode(w))).decode())


path = sys.argv[1]
old = json.load(open(path)) if os.path.exists(path) else {}
hist = old.get("history", [])
today = datetime.datetime.now(IST).date()
for d in old.get("draws", []):
    if not d.get("names") or any(h["date"] == d["date"] for h in hist):
        continue
    hist.append({"date": d["date"], "title": d.get("title", "Lucky 101"), "winner": d["names"][dec(d["w"], d["date"])], "count": len(d["names"])})

out = {"history": hist[-60:], "draws": []}
if sys.argv[2] == "--note":
    out["note"] = sys.argv[3]
else:
    spec = json.load(open(sys.argv[2]))
    h, m = map(int, spec.get("start", "12:00").split(":"))
    t0 = datetime.datetime.combine(today, datetime.time(h, m), IST)
    gap = int(spec.get("gap_sec", 120))
    for k, d in enumerate(spec["draws"]):
        raw = [n if isinstance(n, dict) else {"name": n} for n in d["names"]]
        raw = [r for r in raw if str(r.get("name", "")).strip()]
        secrets.SystemRandom().shuffle(raw)  # shuffle the order of names on each wheel
        names = [r["name"].strip() for r in raw]
        by = [str(r.get("by", "")).strip() for r in raw]
        assert names, "draw has no names: " + d["date"]
        idx = secrets.randbelow(len(names))
        out["draws"].append({
            "date": d["date"],
            "title": d.get("title", "Lucky Draw"),
            "range": d.get("range", ""),
            "spinAt": (t0 + datetime.timedelta(seconds=gap * k)).isoformat(),
            "names": names,
            "by": by,
            "w": enc(idx, d["date"]),
        })
        print(f"{d.get('title','Lucky Draw')}\t{d['date']}\t{names[idx]}\t{by[idx]}")
json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
