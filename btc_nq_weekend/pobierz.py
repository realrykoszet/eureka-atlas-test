"""Pobiera notowania BTC-USD i NQ=F z Yahoo (yfinance) do folderu dane/."""
import os, yfinance as yf
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dane")
for t, kw in [("BTC-USD", dict(start="2014-09-01", interval="1d")),
              ("NQ=F", dict(start="2014-09-01", interval="1d")),
              ("BTC-USD", dict(period="730d", interval="1h")),
              ("NQ=F", dict(period="730d", interval="1h"))]:
    d = yf.download(t, auto_adjust=False, progress=False, **kw)
    d.columns = [c[0] for c in d.columns]
    f = os.path.join(D, t.replace("=", "") + "_" + kw["interval"] + ".csv")
    d.to_csv(f)
    print(f, len(d), d.index[0], d.index[-1])
