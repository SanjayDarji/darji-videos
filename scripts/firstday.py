import io, urllib.request, datetime as dt, csv
UA = {"User-Agent": "Mozilla/5.0", "Accept": "*/*"}
def close_on(d):
    u = f"https://nsearchives.nseindia.com/content/indices/ind_close_all_{d:%d%m%Y}.csv"
    try: txt = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode("utf-8", "ignore")
    except Exception as e: return None
    for r in csv.reader(io.StringIO(txt)):
        if r and r[0].strip().lower() in ("nifty 50", "s&p cnx nifty", "cnx nifty"): return float(r[5])
    return None
for y in range(2007, 2027):
    j1 = dt.date(y, 1, 1)
    c1 = close_on(j1) if j1.weekday() < 5 else None
    d = dt.date(y - 1, 12, 31); p = None
    while p is None and d.day > 20:
        p = close_on(d) if d.weekday() < 5 else None
        if p is None: d -= dt.timedelta(days=1)
    print(f"ROW NIFTY {y} jan1={'weekend' if j1.weekday()>=5 else c1} prev={d} {p}", flush=True)
