import pandas as pd, yfinance as yf
for t, nm in (("^NSEI", "NIFTY"), ("^BSESN", "SENSEX")):
    d = yf.download(t, start="2006-12-01", end="2027-01-02", progress=False, auto_adjust=False)
    c = d["Close"]; c = c.iloc[:, 0] if isinstance(c, pd.DataFrame) else c; c = c.dropna()
    print("==", nm)
    for y in range(2007, 2028):
        prev = c[(c.index >= f"{y-1}-12-01") & (c.index <= f"{y-1}-12-31")]; cur = c[(c.index >= f"{y}-01-01") & (c.index <= f"{y}-01-10")]
        if len(prev) == 0 or len(cur) == 0: print(y, "missing"); continue
        p0, p1 = float(prev.iloc[-1]), float(cur.iloc[0])
        print(f"ROW {nm} {y} {prev.index[-1].date()} {p0:.2f} {cur.index[0].date()} {p1:.2f} {p1-p0:+.2f} {100*(p1/p0-1):+.2f}")
