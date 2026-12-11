"""NQ po spadkach BTC: dane dzienne 2014-2026.
btc_we = BTC zamkniecie doby UTC piatek -> niedziela; btc_3d = czwartek -> niedziela.
gap = otwarcie NQ (niedziela wieczor) / zamkniecie piatku; mon = zamkniecie poniedzialku / zamkniecie piatku;
mon_low = dolek poniedzialku / zamkniecie piatku; rng = (max-min poniedzialku) / zamkniecie piatku; week = nastepny piatek / piatek.
Zapisuje wyniki/weekendy_dzienne.csv."""
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
b = pd.read_csv(f"{H}/dane/BTC-USD_1d.csv", index_col=0, parse_dates=True)
n = pd.read_csv(f"{H}/dane/NQF_1d.csv", index_col=0, parse_dates=True).dropna(subset=["Close"])
nd = n.index
rows = []
for f in b.index[b.index.dayofweek == 4]:
    s, t = f + pd.Timedelta(days=2), f - pd.Timedelta(days=1)
    if s not in b.index or t not in b.index: continue
    prev, nxt = nd[nd <= f], nd[nd > f]
    if len(prev) < 2 or len(nxt) < 6 or (f - prev[-1]).days > 1: continue
    pf, m = prev[-1], nxt[0]
    fc = n.Close[pf]; wk = nxt[nxt <= f + pd.Timedelta(days=7)]
    rows.append(dict(fri=f.date(), btc_we=b.Close[s]/b.Close[f]-1, btc_3d=b.Close[s]/b.Close[t]-1,
        nq_fri=fc/n.Close[prev[-2]]-1, gap=n.Open[m]/fc-1, mon=n.Close[m]/fc-1, mon_oc=n.Close[m]/n.Open[m]-1,
        mon_low=n.Low[m]/fc-1, rng=(n.High[m]-n.Low[m])/fc, week=n.Close[wk[-1]]/fc-1))
w = pd.DataFrame(rows)
os.makedirs(f"{H}/wyniki", exist_ok=True); w.to_csv(f"{H}/wyniki/weekendy_dzienne.csv", index=False)
def summ(x, name):
    if len(x) == 0: print(f"{name:36s} n=0"); return
    p = lambda v: f"{v*100:+.2f}%"
    print(f"{name:36s} n={len(x):3d} | luka med {p(x.gap.median())} ujemna {100*(x.gap<0).mean():.0f}% | pon med {p(x.mon.median())} plus {100*(x.mon>0).mean():.0f}%"
          f" | dolek pon med {p(x.mon_low.median())} | zakres med {x.rng.median()*100:.2f}% | tydzien med {p(x.week.median())} plus {100*(x.week>0).mean():.0f}%")
for lab, ww in [("2014-2026", w), ("2020-2026", w[w.fri >= pd.Timestamp("2020-01-01").date()])]:
    print("=====", lab, f"({len(ww)} weekendow)")
    summ(ww, "wszystkie weekendy")
    summ(ww[ww.nq_fri <= -0.02], "NQ pt <= -2% (dowolny BTC)")
    for th in (-0.05, -0.08, -0.10): summ(ww[ww.btc_we <= th], f"BTC weekend <= {th:.0%}")
    summ(ww[ww.btc_3d <= -0.10], "BTC czw->niedz <= -10%")
    summ(ww[(ww.btc_3d <= -0.10) & (ww.nq_fri <= -0.01)], "BTC czw->niedz<=-10% i NQ pt<=-1%")
x = w[(w.btc_we <= -0.08) | (w.btc_3d <= -0.10)].copy()
for c in x.columns[1:]: x[c] = (x[c]*100).round(1)
print("\nPrzypadki (w %):"); print(x.to_string(index=False))
