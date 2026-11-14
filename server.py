#!/usr/bin/env python3
"""Risco de queimadas a partir do histórico do NASA FIRMS (sem dependências).
  export FIRMS_MAP_KEY=sua_chave     (Windows: set FIRMS_MAP_KEY=sua_chave)
  python server.py fetch 3           # baixa 3 anos de histórico (pode interromper e retomar)
  python server.py                   # abre em http://localhost:8000
"""
import os, sys, json, csv, io, math, time, datetime as dt, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

KEY = os.environ.get("FIRMS_MAP_KEY", "")
BASE = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
BBOX = "-74,-34.5,-34,6"            # Brasil: oeste,sul,leste,norte
SP, NRT = "VIIRS_SNPP_SP", "VIIRS_SNPP_NRT"
CELL, CHUNK = 0.1, 5                # células de 0,1° (~11 km); lotes de 5 dias
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "history.json")
D = dt.date

def wk(d): return min(51, (d.timetuple().tm_yday - 1) // 7)

def ok(r):  # descarta confiança baixa
    c = (r.get("confidence") or "").strip().lower()
    return not (c in ("l", "low") or (c.isdigit() and int(c) < 30))

def dist(a, b, c, d):  # km
    p = math.pi / 180
    return 6371 * math.hypot((d - b) * p * math.cos((a + c) * p / 2), (c - a) * p)

def get(src, bbox, days, date):
    url = f"{BASE}/{KEY}/{src}/{bbox}/{days}/{date}"
    for t in range(3):
        try:
            txt = urllib.request.urlopen(url, timeout=120).read().decode()
            break
        except Exception:
            if t == 2: raise
            time.sleep(5 * (t + 1))
    if not txt.startswith("latitude"): raise RuntimeError(txt.strip()[:200] or "resposta vazia da API")
    return [r for r in csv.DictReader(io.StringIO(txt)) if ok(r)]

def save(db): json.dump(db, open(DB, "w"), separators=(",", ":"))

def fetch(years):
    if not KEY: sys.exit("Defina a variável FIRMS_MAP_KEY antes.")
    db = json.load(open(DB)) if os.path.exists(DB) else {"cells": {}, "done": []}
    done, today, n = set(db["done"]), D.today(), 0
    d = today - dt.timedelta(days=365 * years)
    d -= dt.timedelta(days=d.toordinal() % CHUNK)      # alinha os lotes entre execuções
    db["from"] = min(db.get("from", d.isoformat()), d.isoformat())
    while d + dt.timedelta(days=CHUNK) <= today:
        ds = d.isoformat()
        if ds not in done:
            src = SP if (today - d).days > 100 else NRT
            for r in get(src, BBOX, CHUNK, ds):
                a = D.fromisoformat(r["acq_date"])
                k = f"{math.floor(float(r['latitude']) / CELL)},{math.floor(float(r['longitude']) / CELL)}"
                c = db["cells"].setdefault(k, {}); kk = f"{a.year}:{wk(a)}"; c[kk] = c.get(kk, 0) + 1
            done.add(ds); db["done"] = sorted(done)
            db["to"] = max(db.get("to", ds), (d + dt.timedelta(days=CHUNK - 1)).isoformat())
            n += 1; print(ds, src, f"({len(db['cells'])} células)", flush=True)
            if n % 10 == 0: save(db)
            time.sleep(0.5)
        d += dt.timedelta(days=CHUNK)
    save(db); print("Pronto.")

_c = {}
def db():
    if not os.path.exists(DB): raise RuntimeError("Sem histórico. Rode: python server.py fetch 3")
    m = os.path.getmtime(DB)
    if _c.get("m") != m: _c.clear(); _c.update(m=m, d=json.load(open(DB)))
    return _c["d"]

def window(date, h): return sorted({wk(date + dt.timedelta(i)) for i in range(h + 1)})

def years_for(ws, d0):
    a, b = D.fromisoformat(d0["from"]), D.fromisoformat(d0["to"])
    return [y for y in range(a.year, b.year + 1)
            if all(a <= D(y, 1, 1) + dt.timedelta(7 * w) and D(y, 1, 1) + dt.timedelta(7 * w + 6) <= b for w in ws)]

def cells_in(lat, lon, r):
    dl = r / 111; dn = r / (111 * max(.2, math.cos(math.radians(lat))))
    out = []
    for i in range(math.floor((lat - dl) / CELL), math.floor((lat + dl) / CELL) + 1):
        for j in range(math.floor((lon - dn) / CELL), math.floor((lon + dn) / CELL) + 1):
            if dist(lat, lon, (i + .5) * CELL, (j + .5) * CELL) <= r: out.append(f"{i},{j}")
    return out

def risk(lat, lon, r, h, date):
    d0 = db(); cl = [d0["cells"][k] for k in cells_in(lat, lon, r) if k in d0["cells"]]
    ws = window(date, h); ys = years_for(ws, d0)
    cnt = {y: sum(c.get(f"{y}:{w}", 0) for c in cl for w in ws) for y in ys}
    hits = [y for y in ys if cnt[y] > 0]; n = len(ys)
    p = (len(hits) + .5) / (n + 1) if n else None      # estimativa suavizada (Jeffreys)
    prof = []
    for w in range(52):
        yw = years_for([w], d0)
        prof.append(round(sum(1 for y in yw if any(f"{y}:{w}" in c for c in cl)) / len(yw), 2) if yw else None)
    lv = 0 if p is None else int(p >= .15) + int(p >= .4) + int(p >= .7)
    rec, bump = None, False
    if date == D.today() and KEY:                       # atividade dos últimos 5 dias (NRT)
        try:
            dl = r / 111; dn = r / (111 * max(.2, math.cos(math.radians(lat))))
            box = f"{lon - dn:.3f},{lat - dl:.3f},{lon + dn:.3f},{lat + dl:.3f}"
            rows = get(NRT, box, 5, (D.today() - dt.timedelta(4)).isoformat())
            rec = sum(1 for x in rows if dist(lat, lon, float(x["latitude"]), float(x["longitude"])) <= r)
            if rec >= 3 and lv < 3 and p is not None: lv += 1; bump = True
        except Exception: rec = None
    return {"p": p, "n": n, "hits": hits, "contagem": cnt, "perfil": prof, "janela": ws,
            "nivel": lv, "ajuste": bump, "recentes": rec}

_dc = {}
def density(date, h):
    d0 = db(); ws = window(date, h); ys = years_for(ws, d0); key = (tuple(ws), tuple(ys), d0["to"])
    if key not in _dc:
        pts = []
        if ys:
            for k, c in d0["cells"].items():
                m = sum(1 for y in ys if any(f"{y}:{w}" in c for w in ws))
                if m:
                    i, j = k.split(","); pts.append([round((int(i) + .5) * CELL, 3), round((int(j) + .5) * CELL, 3), round(m / len(ys), 2)])
        _dc.clear(); _dc[key] = {"pts": pts, "n": len(ys)}
    return _dc[key]

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, ct="application/json", code=200):
        self.send_response(code); self.send_header("Content-Type", ct); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            date = D.fromisoformat(q["date"]) if q.get("date") else D.today()
            h = max(1, min(60, int(q.get("h", 7))))
            if u.path == "/": self.send(open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
            elif u.path == "/api/risk":
                self.send(json.dumps(risk(float(q["lat"]), float(q["lon"]), float(q.get("r", 25)), h, date)).encode())
            elif u.path == "/api/density": self.send(json.dumps(density(date, h)).encode())
            else: self.send(b"{}", code=404)
        except Exception as e:
            self.send(json.dumps({"erro": str(e)}).encode(), code=500)

if __name__ == "__main__":
    if sys.argv[1:2] == ["fetch"]: fetch(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    else:
        print("Abra http://localhost:8000"); ThreadingHTTPServer(("127.0.0.1", 8000), H).serve_forever()
