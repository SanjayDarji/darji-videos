import json, urllib.request, datetime as dt
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept": "application/json, text/plain, */*"}
def nifty(y):
    body = json.dumps({"cinfo": json.dumps({"name": "NIFTY 50", "startDate": f"20-Dec-{y-1}", "endDate": f"06-Jan-{y}", "indexName": "NIFTY 50"})}).encode()
    h = dict(UA); h.update({"Content-Type": "application/json; charset=UTF-8", "Origin": "https://niftyindices.com", "Referer": "https://niftyindices.com/reports/historical-data"})
    r = urllib.request.urlopen(urllib.request.Request("https://niftyindices.com/Backpage.aspx/getHistoricaldatatabletoString", body, h), timeout=40).read()
    rows = json.loads(json.loads(r)["d"])
    return sorted([(dt.datetime.strptime(x["HistoricalDate"], "%d %b %Y").date(), float(x["CLOSE"])) for x in rows])
def sensex(y):
    u = f"https://api.bseindia.com/BseIndiaAPI/api/IndexArchDaily/w?fmdt=20/12/{y-1}&index=SENSEX&period=D&todt=06/01/{y}"
    h = dict(UA); h.update({"Referer": "https://www.bseindia.com/", "Origin": "https://www.bseindia.com"})
    rows = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=40).read())["Table"]
    out = []
    for x in rows:
        ds = x.get("tdate") or x.get("TDATE") or x.get("Date")
        for f in ("%Y-%m-%dT%H:%M:%S", "%d-%m-%Y", "%d %b %Y", "%d/%m/%Y"):
            try: d = dt.datetime.strptime(ds[:19], f).date(); break
            except Exception: d = None
        cl = x.get("I_close") or x.get("CLOSE") or x.get("Close")
        if d and cl: out.append((d, float(cl)))
    if not out: print("BSE raw", rows[:1])
    return sorted(out)
for nm, fn in (("NIFTY", nifty), ("SENSEX", sensex)):
    for y in range(2007, 2027):
        try:
            s = fn(y); prev = [r for r in s if r[0].year == y - 1]; cur = [r for r in s if r[0].year == y]
            p0, c1 = prev[-1], cur[0]
            print(f"ROW {nm} {y} {p0[0]} {p0[1]:.2f} {c1[0]} {c1[1]:.2f} {c1[1]-p0[1]:+.2f} {100*(c1[1]/p0[1]-1):+.2f}", flush=True)
        except Exception as e: print("FAIL", nm, y, repr(e)[:200], flush=True)
