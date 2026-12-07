"""Szacunek GEX (gamma exposure) dla QQQ i NDX z lancucha opcji Yahoo, przeliczony na poziomy NQ.
Zalozenie standardowe: dealerzy maja dlugie call i krotkie put (call +, put -). OI z poprzedniego zamkniecia.
GEX strike = gamma * OI * 100 * S^2 * 0.01 (dolary na 1% ruchu). Gamma flip = cena, przy ktorej suma GEX zmienia znak."""
import sys, numpy as np, pandas as pd, yfinance as yf, datetime as dt
from scipy.stats import norm
def gamma(S, K, T, iv):
    T = np.maximum(T, 0.5/365); d1 = (np.log(S/K) + 0.5*iv**2*T) / (iv*np.sqrt(T)); return norm.pdf(d1) / (S*iv*np.sqrt(T))
def last(tk):
    h = yf.Ticker(tk).history(period="2d", interval="1m", prepost=True); return float(h.Close.iloc[-1]), h.index[-1]
nq, tnq = last("NQ=F"); print("NQ teraz", nq, tnq)
out = {}
for tk, maxexp in [("QQQ", 12), ("^NDX", 10)]:
    try:
        t = yf.Ticker(tk); S, ts = last(tk); exps = t.options[:maxexp]; rows = []
        today = dt.date.today()
        for e in exps:
            ch = t.option_chain(e); T = max((dt.date.fromisoformat(e) - today).days, 0) / 365 + 0.5/365
            for df, sgn in ((ch.calls, 1), (ch.puts, -1)):
                d = df[["strike", "openInterest", "impliedVolatility"]].copy(); d["sgn"] = sgn; d["T"] = T; d["exp"] = e; rows.append(d)
        o = pd.concat(rows).fillna(0); o = o[(o.openInterest > 0) & (o.strike > S*0.8) & (o.strike < S*1.2)]
        o["iv"] = o.impliedVolatility.where(o.impliedVolatility.between(0.05, 1.5), 0.25)
        o["gex"] = o.sgn * gamma(S, o.strike, o["T"], o.iv) * o.openInterest * 100 * S*S*0.01
        k = o.groupby("strike").agg(gex=("gex", "sum")); k["call"] = o[o.sgn > 0].groupby("strike").gex.sum(); k["put"] = o[o.sgn < 0].groupby("strike").gex.sum(); k = k.fillna(0)
        grid = np.linspace(S*0.9, S*1.1, 201)
        tot = np.array([(o.sgn * gamma(g, o.strike, o["T"], o.iv) * o.openInterest * 100 * g*g*0.01).sum() for g in grid])
        cr = [grid[i] - tot[i]*(grid[i+1]-grid[i])/(tot[i+1]-tot[i]) for i in range(len(grid)-1) if tot[i]*tot[i+1] < 0]
        flip = min(cr, key=lambda v: abs(v-S)) if cr else None
        ratio = nq / S
        if tk.startswith("^"):  # indeks nie jest notowany przed sesja: przelicznik z ostatnich wspolnych zamkniec dziennych
            a = yf.Ticker("NQ=F").history(period="10d").Close; b = t.history(period="10d").Close
            a.index = a.index.date; b.index = b.index.date; cm = sorted(set(a.index) & set(b.index))[-1]; ratio = a[cm] / b[cm]
        print(f"\n=== {tk}: cena {S:.2f} ({ts}), wygasniecia {exps[0]}..{exps[-1]}, przelicznik na NQ x{ratio:.4f}")
        print(f"suma GEX przy obecnej cenie: {o.gex.sum()/1e9:+.2f} mld $ na 1% | 0DTE/najblizsze ({exps[0]}): {o[o.exp==exps[0]].gex.sum()/1e9:+.2f} mld")
        print("gamma flip:", None if flip is None else f"{flip:.2f} -> NQ {flip*ratio:.0f}", "| wszystkie przejscia:", [round(v*ratio) for v in cr])
        near = k[(k.index > S*0.93) & (k.index < S*1.07)]
        def show(s, nm):
            print(nm + ":", ", ".join(f"{st:g} (NQ {st*ratio:.0f}; {v/1e9:+.2f})" for st, v in s.items()))
        show(near.call.nlargest(5), "najwieksze sciany call"); show(near.put.nsmallest(5), "najwieksze sciany put")
        show(near.gex.nlargest(4), "najwiekszy GEX netto dodatni"); show(near.gex.nsmallest(4), "najwiekszy GEX netto ujemny")
        k.assign(nq=(k.index*ratio).round()).to_csv(f"gex_{tk.strip('^')}_{today}.csv")
    except Exception as ex: print(tk, "blad:", repr(ex))
