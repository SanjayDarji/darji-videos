import io, os, sys, time, urllib.request
import pandas as pd, numpy as np, yfinance as yf
OUT = "data/seasonality"; os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0", "Accept": "*/*"}
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "ignore")
src = None
for url in ["https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv", "https://archives.nseindia.com/content/equities/EQUITY_L.csv"]:
    try:
        df = pd.read_csv(io.StringIO(get(url))); df.columns = [c.strip() for c in df.columns]
        syms = df[df["SERIES"].str.strip().isin(["EQ", "BE"])]["SYMBOL"].str.strip().tolist(); names = dict(zip(df["SYMBOL"].str.strip(), df["NAME OF COMPANY"].str.strip()))
        src = url; break
    except Exception as e: print("list fail", url, e)
if src is None:
    df = pd.read_csv(io.StringIO(get("https://niftyindices.com/IndexConstituent/ind_nifty500list.csv")))
    syms = df["Symbol"].tolist(); names = dict(zip(df["Symbol"], df["Company Name"])); src = "nifty500"
print("universe", src, len(syms), flush=True)
closes, vols = {}, {}
for i in range(0, len(syms), 150):
    batch = [s + ".NS" for s in syms[i:i + 150]]
    for att in range(3):
        try:
            d = yf.download(batch, start="2015-12-01", end="2026-12-31", progress=False, auto_adjust=True, group_by="ticker", threads=True); break
        except Exception as e: print("retry", e); time.sleep(10)
    for t in batch:
        try:
            c = d[t]["Close"].dropna(); v = d[t]["Volume"].dropna()
            if len(c) > 200: closes[t[:-3]] = c; vols[t[:-3]] = v
        except Exception: pass
    print(i, len(closes), flush=True)
nifty = yf.download("^NSEI", start="2015-12-01", end="2026-12-31", progress=False, auto_adjust=True)["Close"]
nifty = nifty.iloc[:, 0] if isinstance(nifty, pd.DataFrame) else nifty
def seas(c):
    jan, wk = {}, {}
    for y in range(2016, 2027):
        dec = c[(c.index >= f"{y-1}-12-01") & (c.index <= f"{y-1}-12-31")]
        j = c[(c.index >= f"{y}-01-01") & (c.index <= f"{y}-01-31")]
        if len(dec) < 5 or len(j) < 15: continue
        base = float(dec.iloc[-1]); jan[y] = float(j.iloc[-1]) / base - 1; wk[y] = float(j.iloc[min(4, len(j) - 1)]) / base - 1
    return jan, wk
nj, nw = seas(nifty)
pd.DataFrame({"jan": nj, "week1": nw}).to_csv(f"{OUT}/nifty.csv")
rows = []
for s, c in closes.items():
    jan, wk = seas(c)
    if len(jan) < 8: continue
    v = vols[s]; last = c[c.index >= "2026-01-01"]; tv = (last * v.reindex(last.index)).median() / 1e7 if len(last) > 50 else np.nan
    J = np.array(list(jan.values())); K = np.array(list(wk.values()))
    beat = np.mean([jan[y] > nj.get(y, 0) for y in jan])
    r = dict(symbol=s, name=names.get(s, ""), years=len(J), jan_win=(J > 0).mean(), jan_avg=J.mean(), jan_med=np.median(J), jan_worst=J.min(), jan_beat_nifty=beat,
             wk_win=(K > 0).mean(), wk_avg=K.mean(), wk_med=np.median(K), wk_worst=K.min(), med_turnover_cr_2026=tv, last_close=float(c.iloc[-1]))
    for y in range(2016, 2027): r[f"jan{y}"] = jan.get(y, np.nan); r[f"wk{y}"] = wk.get(y, np.nan)
    rows.append(r)
R = pd.DataFrame(rows); R.to_csv(f"{OUT}/all_stocks.csv", index=False, float_format="%.4f")
print("scored", len(R), "source", src)
print("NIFTY", {y: round(100 * v, 2) for y, v in nj.items()}, {y: round(100 * v, 2) for y, v in nw.items()})
