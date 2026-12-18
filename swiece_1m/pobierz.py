"""Zapisuje swiece 1-minutowe NQ=F z Yahoo (ostatnie 7 dni) do plikow dziennych. Istniejacy plik jest nadpisywany tylko wtedy,
gdy nowy ma co najmniej tyle samo swiec (Yahoo obcina najstarszy dzien)."""
import os, time, pandas as pd, yfinance as yf
H = os.path.dirname(os.path.abspath(__file__))
for a in range(6):
    h = yf.Ticker("NQ=F").history(period="7d", interval="1m", prepost=True)
    if len(h): break
    time.sleep(20)
h.index = h.index.tz_convert("America/New_York"); h = h[["Open", "High", "Low", "Close", "Volume"]]
# 14.12.2026 o 11:30 NY Yahoo przelaczylo NQ=F z serii grudniowej (NQZ26) na marcowa (NQH27, ok. +277 pkt).
# Pliki NQ_1m do 14.12 wlacznie to seria grudniowa i nie sa nadpisywane; od 15.12 seria marcowa.
# Osobne pliki NQZ26_1m_* i NQH27_1m_* z 13-14.12 zawieraja obie serie.
ZAMROZONE_DO = pd.Timestamp("2026-12-14").date()
for d, g in h.groupby(h.index.date):
    if d <= ZAMROZONE_DO: continue
    f = f"{H}/NQ_1m_{d}.csv"; old = len(pd.read_csv(f)) if os.path.exists(f) else 0
    if len(g) >= old: g.to_csv(f); print(d, "zapisano", len(g), "(bylo", old, ")")
    else: print(d, "pominieto: nowy krotszy", len(g), "<", old)
d = h.index[-1].date(); s = h[h.index.date == d].between_time("09:30", "15:59")
if len(s): print("sesja", d, "open", s.Open.iloc[0], "high", s.High.max(), s.High.idxmax().strftime("%H:%M"), "low", s.Low.min(), s.Low.idxmin().strftime("%H:%M"), "close", s.Close.iloc[-1])
