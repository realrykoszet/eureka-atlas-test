"""Szacunek GEX (gamma exposure) dla Nasdaq 100 z opcji QQQ i NDX (Yahoo), przeliczony na poziomy NQ.

Metoda (wersja 2, 7.12.2026):
- wszystkie terminy wygasania, strike +/-20% od ceny; otwarte pozycje (OI) z ostatniego zamkniecia
- zmiennosc NIE z Yahoo (przed sesja jest bledna): liczona z cen ostatnich transakcji z ostatniej sesji
  i ceny instrumentu bazowego z tej samej minuty, wygladzona parabola dla kazdego terminu;
  gdy brak danych: sasiedni termin, a na koncu indeks VXN
- czas do wygasniecia liczony do 16:00 NY w dniu wygasniecia
- GEX strike = gamma * OI * 100 * S^2 * 0.01 (dolary na 1% ruchu); call +, put - (zalozenie: dealerzy maja
  kupione call i sprzedane put)
- gamma flip: cena, przy ktorej suma GEX (QQQ + NDX razem) zmienia znak; zmiennosc stala dla danego strike
- przelicznik na NQ: mediana ilorazu NQ / instrument z ostatnich wspolnych minut notowan
Uzycie: python3 gex.py            (zapisuje poziomy/AAAA-MM-DD.json i dopisuje wiersz do poziomy_historia.csv)
"""
import os, sys, json, time, datetime as dt
import numpy as np, pandas as pd, yfinance as yf
from scipy.stats import norm
from scipy.optimize import brentq

H = os.path.dirname(os.path.abspath(__file__))
NY = "America/New_York"
R = 0.04


def retry(f, n=6, wait=20):
    for a in range(n):
        try:
            v = f()
            if v is not None and len(v) > 0:
                return v
        except Exception as e:
            err = e
        time.sleep(wait)
    raise RuntimeError("Yahoo nie zwrocilo danych")


def minutes(tk):
    h = retry(lambda: yf.Ticker(tk).history(period="7d", interval="1m", prepost=True))
    return h.Close.tz_convert(NY)


def bs_price(S, K, T, iv, call):
    d1 = (np.log(S / K) + (R + 0.5 * iv * iv) * T) / (iv * np.sqrt(T)); d2 = d1 - iv * np.sqrt(T)
    return S * norm.cdf(d1) - K * np.exp(-R * T) * norm.cdf(d2) if call else K * np.exp(-R * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def bs_gamma(S, K, T, iv):
    d1 = (np.log(S / K) + (R + 0.5 * iv * iv) * T) / (iv * np.sqrt(T))
    return norm.pdf(d1) / (S * iv * np.sqrt(T))


def implied(price, S, K, T, call):
    try:
        return brentq(lambda v: bs_price(S, K, T, v, call) - price, 0.03, 3.0, xtol=1e-4)
    except Exception:
        return np.nan


def chain(tk):
    t = yf.Ticker(tk); exps = retry(lambda: t.options); rows = []
    for e in exps:
        ch = retry(lambda: [t.option_chain(e)])[0]
        for df, call in ((ch.calls, True), (ch.puts, False)):
            d = df[["strike", "openInterest", "lastPrice", "lastTradeDate"]].copy(); d["call"] = call; d["exp"] = e; rows.append(d)
        time.sleep(0.3)
    o = pd.concat(rows, ignore_index=True); o["openInterest"] = o.openInterest.fillna(0)
    return o, len(exps)


def build(tk, px, now, vxn):
    """Zwraca tabele kontraktow z dopasowana zmiennoscia i diagnostyke."""
    o, nexp = chain(tk)
    o["expdt"] = pd.to_datetime(o.exp).dt.tz_localize(NY) + pd.Timedelta(hours=16)
    o["trade"] = pd.to_datetime(o.lastTradeDate, utc=True).dt.tz_convert(NY)
    rth = px.between_time("09:30", "15:59")
    last_day = rth.index[-1].date() if rth.index[-1].date() < now.date() or now.time() >= dt.time(9, 45) else rth[rth.index.date < now.date()].index[-1].date()
    day = rth[rth.index.date == last_day]
    S_close = float(day.iloc[-1])
    # zmiennosc z transakcji z ostatniej sesji, opcje poza pieniadzem, cena bazowa z minuty transakcji
    q = o[(o.trade.dt.date == last_day) & (o.lastPrice > 0.03)].copy()
    q = q[(q.trade.dt.time >= dt.time(9, 31)) & (q.trade.dt.time <= dt.time(16, 0))].sort_values("trade")
    q["S"] = pd.merge_asof(q[["trade"]], day.rename("S").reset_index().rename(columns={day.index.name or "index": "trade"}).rename(columns={"Datetime": "trade"}), on="trade", direction="backward").S.values
    q = q.dropna(subset=["S"])
    q = q[((q.call) & (q.strike >= q.S)) | ((~q.call) & (q.strike <= q.S))]
    q["T"] = ((q.expdt - q.trade).dt.total_seconds() / 31557600).clip(lower=1 / 8766)
    q = q[(q.expdt > q.trade) & (abs(np.log(q.strike / q.S)) < 0.25)]
    q["iv"] = [implied(p, s, k, T, c) for p, s, k, T, c in zip(q.lastPrice, q.S, q.strike, q["T"], q.call)]
    q = q[q.iv.between(0.05, 1.5)]; q["k"] = np.log(q.strike / q.S)
    fits = {}
    for e, g in q.groupby("exp"):
        if len(g) >= 8 and g.k.max() - g.k.min() > 0.02:
            fits[e] = (np.polyfit(g.k, g.iv, 2), g.k.min(), g.k.max())
    exps = sorted(o.exp.unique()); fitted = sorted(fits)
    def iv_for(e, k):
        if fitted:
            src = e if e in fits else min(fitted, key=lambda f: abs((pd.Timestamp(f) - pd.Timestamp(e)).days))
            co, lo, hi = fits[src]
            return np.clip(np.polyval(co, np.clip(k, lo, hi)), 0.06, 1.5)
        return np.full_like(k, vxn, dtype=float)
    o = o[(o.openInterest > 0) & (o.expdt > now)].copy()
    o["T"] = ((o.expdt - now).dt.total_seconds() / 31557600).clip(lower=1 / 8766)
    o["iv"] = np.nan
    for e, idx in o.groupby("exp").groups.items():
        o.loc[idx, "iv"] = iv_for(e, np.log(o.loc[idx, "strike"].values / S_close))
    atm = {e: float(iv_for(e, np.array([0.0]))[0]) for e in exps[:6]}
    diag = dict(terminy=nexp, terminy_z_wlasna_zmiennoscia=len(fits), transakcje_do_zmiennosci=len(q), sesja_zrodlowa=str(last_day),
                oi_lacznie=int(o.openInterest.sum()), zmiennosc_atm_najblizsze={k: round(v, 3) for k, v in atm.items()})
    return o, diag


def gex_at(o, S):
    return o.sgn * bs_gamma(S, o.strike.values, o["T"].values, o.iv.values) * o.openInterest.values * 100 * S * S * 0.01


def main():
    now = pd.Timestamp.now(tz=NY)
    nq = minutes("NQ=F"); nq_now = float(nq.iloc[-1])
    try:
        vxn = float(retry(lambda: yf.Ticker("^VXN").history(period="5d")).Close.iloc[-1]) / 100
    except Exception:
        vxn = 0.25
    res = dict(data=str(now.date()), policzono=now.strftime("%Y-%m-%d %H:%M NY"), nq=nq_now, nq_czas=str(nq.index[-1]), vxn=vxn, instrumenty={})
    books = {}
    for tk in ("QQQ", "^NDX"):
        px = minutes(tk)
        j = pd.concat([nq.rename("nq"), px.rename("p")], axis=1, join="inner").dropna().tail(120)
        ratio = float((j.nq / j.p).median())
        o, diag = build(tk, px, now, vxn)
        S = nq_now / ratio
        o = o[(o.strike > S * 0.8) & (o.strike < S * 1.2)].copy(); o["sgn"] = np.where(o.call, 1.0, -1.0)
        o["gex"] = gex_at(o, S)
        k = pd.DataFrame({"call": o[o.call].groupby("strike").gex.sum(), "put": o[~o.call].groupby("strike").gex.sum()}).fillna(0); k["netto"] = k.call + k.put
        k["nq"] = (k.index * ratio).round()
        near = k[(k.index > S * 0.93) & (k.index < S * 1.07)]
        lv = lambda s: [dict(strike=float(st), nq=int(round(st * ratio)), gex_mld=round(v / 1e9, 3)) for st, v in s.items()]
        res["instrumenty"][tk] = dict(cena_rownowazna=round(S, 2), przelicznik=round(ratio, 5), wspolne_minuty=len(j), ostatnia_wspolna_minuta=str(j.index[-1]),
                                      gex_mld=round(o.gex.sum() / 1e9, 3), sciany_call=lv(near.call.nlargest(5)), sciany_put=lv(near.put.nsmallest(5)),
                                      netto_plus=lv(near.netto.nlargest(4)), netto_minus=lv(near.netto.nsmallest(4)), diagnostyka=diag)
        books[tk] = (o, S, ratio)
        os.makedirs(f"{H}/poziomy", exist_ok=True); k.to_csv(f"{H}/poziomy/{now.date()}_{tk.strip('^')}_strike.csv")
    # wspolny profil: ten sam ruch procentowy w obu instrumentach
    ms = np.linspace(-0.10, 0.10, 401)
    tot = np.array([sum(gex_at(o, S * (1 + m)).sum() for o, S, _ in books.values()) for m in ms])
    per = {tk: np.array([gex_at(o, S * (1 + m)).sum() for m in ms]) for tk, (o, S, _) in books.items()}
    def flips(y):
        return [float(nq_now * (1 + ms[i] - y[i] * (ms[i + 1] - ms[i]) / (y[i + 1] - y[i]))) for i in range(len(ms) - 1) if y[i] * y[i + 1] < 0]
    pick = lambda fl: int(round(min(fl, key=lambda v: abs(v - nq_now)))) if fl else None
    res["gex_lacznie_mld"] = round(float(tot[200]) / 1e9, 3)
    res["gamma_flip_nq"] = pick(flips(tot)); res["gamma_flip_nq_wszystkie"] = [int(round(v)) for v in flips(tot)]
    res["gamma_flip_tylko_QQQ"] = pick(flips(per["QQQ"])); res["gamma_flip_tylko_NDX"] = pick(flips(per["^NDX"]))
    pd.DataFrame({"nq": (nq_now * (1 + ms)).round(), "gex_lacznie": tot, "gex_qqq": per["QQQ"], "gex_ndx": per["^NDX"]}).to_csv(f"{H}/poziomy/{now.date()}_profil.csv", index=False)
    json.dump(res, open(f"{H}/poziomy/{now.date()}.json", "w"), indent=1, ensure_ascii=False)
    q, n = res["instrumenty"]["QQQ"], res["instrumenty"]["^NDX"]
    row = dict(data=res["data"], policzono=res["policzono"], nq=nq_now, gex_lacznie_mld=res["gex_lacznie_mld"], flip=res["gamma_flip_nq"],
               flip_qqq=res["gamma_flip_tylko_QQQ"], flip_ndx=res["gamma_flip_tylko_NDX"],
               call1_qqq=q["sciany_call"][0]["nq"], call2_qqq=q["sciany_call"][1]["nq"], put1_qqq=q["sciany_put"][0]["nq"], put2_qqq=q["sciany_put"][1]["nq"],
               call1_ndx=n["sciany_call"][0]["nq"], put1_ndx=n["sciany_put"][0]["nq"])
    hf = f"{H}/poziomy_historia.csv"
    hist = pd.read_csv(hf) if os.path.exists(hf) else pd.DataFrame()
    hist = pd.concat([hist[hist.data != res["data"]] if len(hist) else hist, pd.DataFrame([row])], ignore_index=True)
    hist.to_csv(hf, index=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
