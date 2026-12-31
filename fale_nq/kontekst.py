"""Te same dni spadkowe NQ (<= -2%, zamkniecie w dolnych 25% zakresu), ale podzielone wg kontekstu:
- duzy trend spadkowy: zamkniecie dnia poprzedniego co najmniej 5% ponizej szczytu z 60 sesji ORAZ ponizej sredniej z 50 sesji lub srednia 50 opada
- przed spadkiem bylo odbicie: zamkniecie dnia poprzedniego co najmniej 4% powyzej najnizszego dolka z 15 sesji
Mierzymy w 5 sesjach: powrot do 52% zakresu dnia (odpowiednik 27 300), z tolerancja poglebienia dolka; oraz zmiane po 5 i 10 sesjach."""
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
n = pd.read_csv(f"{H}/../btc_nq_weekend/dane/NQF_1d.csv", index_col=0, parse_dates=True).dropna(subset=["Close"])
c = n.Close; r = c.pct_change(); pos = (c - n.Low) / (n.High - n.Low)
hh60 = n.High.rolling(60).max().shift(1); ll15 = n.Low.rolling(15).min().shift(1); ma50 = c.rolling(50).mean()
pc = c.shift(1)
ctx = pd.DataFrame(dict(od_szczytu60=pc / hh60 - 1, od_dolka15=pc / ll15 - 1, vs_ma50=pc / ma50.shift(1) - 1, ma50_kier=ma50.shift(1) / ma50.shift(11) - 1))
print("Kontekst piatku 4.12.2026 (liczony na czwartkowym zamknieciu):"); print((ctx.iloc[-1] * 100).round(1).to_string())
print("szczyt 60 sesji:", hh60.iloc[-1], "| dolek 15 sesji:", ll15.iloc[-1], "| srednia 50:", round(ma50.iloc[-2]))
ev = [t for t in n.index[(r <= -0.02) & (pos <= 0.25)] if t.year >= 2015 and n.index.get_loc(t) + 10 < len(n)]
LVL = 0.52
def stats(evs, nm):
    if not evs: print(f"{nm}: n=0"); return
    out = {}
    for tol in (0.0, 0.10, 0.20):
        hit = amb = 0
        for t in evs:
            i = n.index.get_loc(t); hi, lo = n.High.iloc[i], n.Low.iloc[i]; rg = hi - lo
            for j in range(i+1, i+6):
                up, dn = n.High.iloc[j] >= lo + LVL*rg, n.Low.iloc[j] < lo - tol*rg
                if up and dn: amb += 1; break
                if up: hit += 1; break
                if dn: break
        out[tol] = (100*(hit+amb)/len(evs), 100*hit/len(evs))
    got = sum(n.High.iloc[n.index.get_loc(t)+1:n.index.get_loc(t)+6].max() >= n.Low[t] + LVL*(n.High[t]-n.Low[t]) for t in evs)
    f5 = pd.Series([c.iloc[n.index.get_loc(t)+5]/c[t]-1 for t in evs]); f10 = pd.Series([c.iloc[n.index.get_loc(t)+10]/c[t]-1 for t in evs])
    print(f"{nm:44s} n={len(evs):3d} | korekta w 5 sesji w ogole {100*got/len(evs):.0f}% | przed nowym dolkiem: {out[0.0][0]:.0f}%/{out[0.0][1]:.0f}% | z tolerancja 10%: {out[0.1][0]:.0f}%/{out[0.1][1]:.0f}% | 20%: {out[0.2][0]:.0f}%/{out[0.2][1]:.0f}%"
          f" | po 5 sesjach med {f5.median()*100:+.1f}% plus {100*(f5>0).mean():.0f}% | po 10 sesjach med {f10.median()*100:+.1f}% plus {100*(f10>0).mean():.0f}%")
x = ctx.loc[ev]
down = (x.od_szczytu60 <= -0.05) & ((x.vs_ma50 < 0) | (x.ma50_kier < 0)); bounce = x.od_dolka15 >= 0.04
print("\n(zwykla/ostrozna)")
stats(ev, "wszystkie dni spadkowe 2015-2026")
stats(list(x.index[down]), "duzy trend spadkowy")
stats(list(x.index[~down]), "bez duzego trendu spadkowego")
stats(list(x.index[bounce]), "po odbiciu >=4% od dolka z 15 sesji")
stats(list(x.index[down & bounce]), "trend spadkowy + wczesniejsze odbicie")
stats(list(x.index[down & ~bounce]), "trend spadkowy, bez odbicia")
stats(list(x.index[~down & (x.od_szczytu60 > -0.03)]), "blisko szczytu (mniej niz 3% od szczytu 60)")
y = x[down & bounce].copy(); y["spadek"] = r.loc[y.index]
print("\nPrzypadki: trend spadkowy + odbicie (w %):"); print((y*100).round(1).to_string())
y.to_csv(f"{H}/kontekst_przypadki.csv")
