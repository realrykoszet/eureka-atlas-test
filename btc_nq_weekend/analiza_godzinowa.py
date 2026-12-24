"""NQ po weekendowych ruchach BTC: dane godzinowe (ok. 2 lata).
btc = BTC od piatku 17:00 NY (zamkniecie NQ) do niedzieli 18:00 NY (otwarcie NQ); btc_low = najnizszy punkt w tym oknie.
gap = otwarcie NQ w niedziele / zamkniecie piatku; mon/low/high = zamkniecie, dolek, szczyt pierwszej doby (do pon. 17:00) / zamkniecie piatku.
Zapisuje wyniki/weekendy_godzinowe.csv."""
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
def load(f):
    d = pd.read_csv(f"{H}/dane/{f}", index_col=0)
    d.index = pd.to_datetime(d.index, utc=True).tz_convert("America/New_York"); return d
b, h = load("BTC-USD_1h.csv"), load("NQF_1h.csv")
rows = []
for f in pd.date_range(h.index[0].date(), h.index[-1].date() - pd.Timedelta(days=3), freq="W-FRI"):
    t0 = pd.Timestamp(f.date().isoformat() + " 17:00", tz="America/New_York"); t1 = t0 + pd.Timedelta(hours=49)
    if t0 < b.index[0]: continue
    hf = h[(h.index < t0) & (h.index >= t0 - pd.Timedelta(hours=8))]
    hs = h[(h.index >= t1) & (h.index < t1 + pd.Timedelta(hours=23))]
    if len(hf) == 0 or len(hs) < 15 or hs.index[0] != t1: continue
    b0, b1, bl = b.Open.asof(t0), b.Open.asof(t1), b.Low[t0:t1].min(); fc = hf.Close.iloc[-1]
    rows.append(dict(fri=f.date(), btc=b1/b0-1, btc_low=bl/b0-1, gap=hs.Open.iloc[0]/fc-1,
                     mon=hs.Close.iloc[-1]/fc-1, low=hs.Low.min()/fc-1, high=hs.High.max()/fc-1))
w = pd.DataFrame(rows)
os.makedirs(f"{H}/wyniki", exist_ok=True); w.to_csv(f"{H}/wyniki/weekendy_godzinowe.csv", index=False)
def s(x, n):
    if len(x) == 0: print(f"{n:20s} n=0"); return
    print(f"{n:20s} n={len(x):3d} | luka med {x.gap.median()*100:+.2f}% ujemna {100*(x.gap<0).mean():.0f}% | doba med {x.mon.median()*100:+.2f}% plus {100*(x.mon>0).mean():.0f}%"
          f" | dolek med {x.low.median()*100:+.2f}% | zakres med {(x.high-x.low).median()*100:.2f}%")
print(f"{len(w)} weekendow, {w.fri.min()} - {w.fri.max()}")
s(w, "wszystkie")
for th in (-0.03, -0.05, -0.07): s(w[w.btc <= th], f"BTC <= {th:.0%}")
print("korelacja BTC-luka", round(w.btc.corr(w.gap), 2), "| BTC-pierwsza doba", round(w.btc.corr(w.mon), 2))
x = w[(w.btc <= -0.04) | (w.btc_low <= -0.07)].copy()
for c in x.columns[1:]: x[c] = (x[c]*100).round(1)
print("\nPrzypadki (w %):"); print(x.to_string(index=False))
