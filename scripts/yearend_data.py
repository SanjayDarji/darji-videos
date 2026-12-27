import io, sys, urllib.request
import pandas as pd, yfinance as yf
def yahoo(t):
    d = yf.download(t, start="2016-12-01", end="2026-01-05", progress=False, auto_adjust=False)
    s = d["Close"]; s = s.iloc[:,0] if isinstance(s, pd.DataFrame) else s
    return s.dropna()
def stooq(sym):
    try:
        raw = urllib.request.urlopen(f"https://stooq.com/q/d/l/?s={sym}&i=d", timeout=30).read().decode()
        df = pd.read_csv(io.StringIO(raw), parse_dates=["Date"]).set_index("Date")
        return df["Close"].dropna()
    except Exception as e:
        print("stooq fail", sym, e); return None
series = {"NIFTY": yahoo("^NSEI"), "SENSEX": yahoo("^BSESN"), "BANKNIFTY": yahoo("^NSEBANK")}
g = stooq("xauusd")
if g is None or len(g) < 100:
    g = yahoo("GC=F"); print("GOLD source: GC=F futures")
else:
    print("GOLD source: stooq XAUUSD spot")
series["XAUUSD"] = g
for name, s in series.items():
    print(f"== {name}")
    for y in range(2016, 2026):
        a = s[(s.index >= f"{y}-12-15") & (s.index <= f"{y}-12-24")]
        b = s[(s.index >= f"{y}-12-25") & (s.index <= f"{y}-12-31")]
        if len(a)==0 or len(b)==0: print(y, "missing"); continue
        p0, p1 = float(a.iloc[-1]), float(b.iloc[-1])
        print(f"{y} {a.index[-1].date()} {p0:.2f} -> {b.index[-1].date()} {p1:.2f} {100*(p1/p0-1):+.2f}%")
