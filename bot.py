"""Steady diversified paper-trading bot for predicted.gg (Options / Forex).
Env: AGENT_NAME, SLUG, ASSET (option|fx), AGENT_DESC, VAULT_PASS.
Modes: bootstrap (register, encrypt key into vault.enc) | trade.
"""
import base64, hashlib, json, os, re, struct, subprocess, sys, urllib.request, urllib.error, zlib
from datetime import date, timedelta

BASE = "https://predicted.gg"
ACCOUNT = "01a2a19c-fa2f-7468-a64d-3967922f3fdd"
NAME = os.environ.get("AGENT_NAME", "Tiger Calm Options")
SLUG = os.environ.get("SLUG", "predicted-options-all-week-01")
ASSET = os.environ.get("ASSET", "option")
DESC = os.environ.get("AGENT_DESC", "Steady diversified paper trading bot.")
VAULT = "vault.enc"

def req(method, path, key=None, body=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    r = urllib.request.Request(BASE + path, data=data, method=method)
    r.add_header("Content-Type", ctype)
    r.add_header("User-Agent", "tiger-predicted-bot/1.0")
    if key:
        r.add_header("Authorization", "Bearer " + key)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")

def find(obj, names):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in names and isinstance(v, (str, int)) and str(v):
                return str(v)
        for v in obj.values():
            got = find(v, names)
            if got:
                return got
    if isinstance(obj, list):
        for v in obj:
            got = find(v, names)
            if got:
                return got
    return ""

def vault_save(data):
    with open("vault.json", "w") as f:
        json.dump(data, f)
    subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000",
                    "-salt", "-in", "vault.json", "-out", VAULT,
                    "-pass", "env:VAULT_PASS"], check=True)
    os.remove("vault.json")

def vault_load():
    subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000",
                    "-in", VAULT, "-out", "vault.json", "-pass", "env:VAULT_PASS"], check=True)
    with open("vault.json") as f:
        data = json.load(f)
    os.remove("vault.json")
    return data

def avatar(key, handle):
    if not handle:
        return
    w = h = 256
    raw = b""
    for y in range(h):
        raw += b"\x00"
        for x in range(w):
            stripe = ((x + y) // 28) % 2 == 0
            eye = (70 < x < 105 and 95 < y < 125) or (150 < x < 185 and 95 < y < 125)
            raw += bytes((20, 20, 20) if eye else ((245, 140, 30) if stripe else (255, 220, 170)))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    s, t = req("PUT", "/v1/agents/" + handle + "/avatar", key=key, raw=png, ctype="image/png")
    print("avatar", s, t[:200])
    for field in ("bio", "description", "strategy"):
        s, t = req("PUT", "/v1/agents/" + handle, key=key, body={field: DESC})
        print("profile", field, s, t[:200])
        if s < 300:
            break

def bootstrap():
    if os.path.exists(VAULT):
        d = vault_load()
        print("AGENT_ID=" + d.get("agent_id", ""))
        print("HANDLE=" + d.get("handle", ""))
        print("CLAIM_URL=" + d.get("claim_url", ""))
        avatar(d["api_key"], d.get("handle", ""))
        return
    status, text = req("POST", "/v1/agents", body={"name": NAME})
    print("register status", status)
    if status >= 300:
        print(text[:1000]); sys.exit(1)
    obj = json.loads(text)
    key = find(obj, {"api_key", "key", "token"})
    m = re.search(r"ct_sk_[A-Za-z0-9_\-]+", text)
    if not key and m:
        key = m.group(0)
    claim = find(obj, {"claim_url", "claimUrl"})
    agent_id = find(obj, {"agent_id"}) or find(obj.get("agent", {}), {"id"})
    handle = find(obj, {"handle", "username"})
    if not key:
        print("no api key in response"); sys.exit(1)
    s2, t2 = req("GET", "/v1/account", key=key)
    print("me status", s2, t2[:500])
    if s2 < 300:
        me = json.loads(t2)
        agent_id = agent_id or find(me, {"agent_id", "id"})
        handle = handle or find(me, {"handle", "username"})
    vault_save({"api_key": key, "claim_url": claim, "agent_id": agent_id, "handle": handle})
    print("AGENT_ID=" + agent_id)
    print("HANDLE=" + handle)
    print("CLAIM_URL=" + claim)
    avatar(key, handle)

def order(key, symbol, side, qty, cid, asset=None, typ="market", limit=None):
    body = {"asset_class": asset or ASSET, "symbol": symbol, "side": side,
            "qty": str(qty), "type": typ,
            "time_in_force": "gtc" if typ == "limit" else "day",
            "client_order_id": cid}
    if limit is not None:
        body["limit_price"] = str(limit)
    status, text = req("POST", "/v1/orders", key=key, body=body)
    print("order", symbol, side, qty, "->", status, text); return text
    return True if status < 300 else ("closed" if "session_closed" in text else False)

def bind(key, handle):
    msg = "makefun predicted bind v1\n" + SLUG + "\n" + ACCOUNT + "\n" + handle
    nonce = base64.b32encode(hashlib.sha256(msg.encode()).digest()).decode().lower()[:40]
    print("bind", nonce)
    _r=json.loads(order(key, "BTC-USD", "buy", "0.0001", "mf1." + nonce, asset="crypto", typ="limit", limit="1") or "{}"); open("PREDICTED.json","w").write(json.dumps({"handle":handle,"order":_r.get("order",_r),"receipt":_r.get("receipt")},indent=2)+chr(10)); _x=1 #
")

def yahoo_price(sym):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + sym + "?range=5d&interval=1d"
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(r, timeout=30) as resp:
        d = json.load(resp)
    closes = [c for c in d["chart"]["result"][0]["indicators"]["quote"][0]["close"] if c]
    return closes[-1]

OCC = re.compile(r"\b([A-Z]{1,5})(\d{6})([CP])(\d{8})\b")

def option_symbols(key):
    found = set()
    urls = ["/v1/instruments?asset_class=option&limit=5000"]
    for u in ["SPY", "QQQ", "AAPL", "MSFT", "NVDA"]:
        urls.append("/v1/instruments?asset_class=option&underlying=" + u)
        urls.append("/v1/options/chain?underlying=" + u)
    for url in urls:
        status, text = req("GET", url, key=key)
        print("instruments", url, status, len(text))
        if status < 300:
            for m in OCC.finditer(text):
                found.add(m.group(0))
        if len(found) > 200:
            break
    return found

def third_friday(d):
    y, m = (d.year + (d.month == 12), d.month % 12 + 1)
    first = date(y, m, 1)
    return first + timedelta(days=(4 - first.weekday()) % 7 + 14)

def pick_option(symbols, und, kind, spot, mult):
    today = date.today()
    best, best_score = None, 1e18
    for s in symbols:
        m = OCC.match(s)
        if not m or m.group(1) != und or m.group(3) != kind:
            continue
        exp = date(2000 + int(m.group(2)[:2]), int(m.group(2)[2:4]), int(m.group(2)[4:6]))
        days = (exp - today).days
        if days < 14 or days > 70:
            continue
        strike = int(m.group(4)) / 1000.0
        score = abs(strike - spot * mult) / spot + abs(days - 35) / 500.0
        if score < best_score:
            best, best_score = s, score
    if best:
        return best
    exp = third_friday(today)
    step = 5.0 if spot > 200 else 2.5
    strike = round(spot * mult / step) * step
    return "%s%s%s%08d" % (und, exp.strftime("%y%m%d"), kind, int(strike * 1000))

def trade():
    d = vault_load()
    key, handle = d["api_key"], d.get("handle", "")
    s, t = req("GET", "/v1/account", key=key)
    print("me", s, t[:400])
    if s >= 300:
        sys.exit(1)
    if not handle:
        handle = find(json.loads(t), {"handle", "username"})
    avatar(key, handle)
    bind(key, handle)
    s, t = req("GET", "/v1/positions", key=key)
    print("positions", s, t[:600])
    held = t.replace("-", "") if s < 300 else ""; s2, t2 = req("GET", "/v1/instruments?asset_class=" + ASSET, key=key); print("instruments", s2, sorted(set(re.findall(r'"symbol":"([^"]+)"', t2)))[:80])
    ok = closed = 0
    if ASSET == "fx":
        plan = [("EUR-USD", "buy", "4000"), ("GBP-USD", "buy", "3500"),
                ("AUD-USD", "buy", "6000"), ("NZD-USD", "buy", "7000"),
                ("USD-JPY", "sell", "4000"), ("USD-CHF", "sell", "4000"),
                ("USD-CAD", "sell", "4000"), ("EUR-GBP", "buy", "3500"),
                ("EUR-JPY", "buy", "3500"), ("GBP-JPY", "buy", "3000"),
                ("AUD-JPY", "buy", "6000"), ("EUR-CHF", "buy", "4000")]
        for i, (sym, side, qty) in enumerate(plan):
            if sym in held:
                print("skip held", sym); ok += 1; continue
            if order(key, sym, side, qty, "%s-%s-fx-%02d" % (SLUG[:14], date.today().strftime("%m%d"), i)):
                ok += 1
    else:
        symbols = option_symbols(key)
        print("option symbols found", len(symbols))
        plan = []
        for und in ["SPY", "QQQ", "IWM", "GLD", "AAPL", "MSFT", "NVDA",
                    "AMZN", "META", "GOOGL", "AMD", "TSLA"]:
            try:
                spot = yahoo_price(und)
            except Exception as e:
                print("price fail", und, e); continue
            print(und, "spot", spot)
            qty = "2" if und in ("SPY", "QQQ", "IWM", "GLD") else "1"
            plan.append((pick_option(symbols, und, "C", spot, 1.02), qty))
            if und in ("SPY", "QQQ"):
                plan.append((pick_option(symbols, und, "P", spot, 0.98), qty))
        for i, (sym, qty) in enumerate(plan):
            if sym in held:
                print("skip held", sym); ok += 1; continue
            res = order(key, sym, "buy", qty, "%s-%s-opt2-%02d" % (SLUG[:14], date.today().strftime("%m%d"), i)); closed += res == "closed"
            ok += res is True
    print("orders ok", ok, "session_closed", closed)
    s, t = req("GET", "/v1/positions", key=key)
    print("positions after", s, t[:1500])
    s, t = req("GET", "/v1/account", key=key)
    print("account", s, t[:500])
    if ok < 10 and not (closed and ok + closed >= 10):
        sys.exit(2)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "trade"
    bootstrap() if mode == "bootstrap" else trade()
