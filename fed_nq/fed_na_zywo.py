"""Pobiera komunikat FOMC i tabele prognoz ze strony Fed zaraz po publikacji i wypisuje najwazniejsze liczby.
Uzycie:  python3 fed_na_zywo.py --data 20261209 --poprz 20261028 [--czekaj 900] [--bez-sep]
  --data   dzien decyzji (adres komunikatu: monetaryRRRRMMDDa.htm, prognozy: fomcprojtablRRRRMMDD.htm)
  --poprz  dzien poprzedniego komunikatu (do porownania zdan)
  --czekaj ile sekund odpytywac strone, jesli dokumentu jeszcze nie ma (co 0,4 s)
Skrypt tylko czyta i porownuje; interpretacja nalezy do czlowieka. Czasy pobrania sa wypisywane."""
import sys, re, html, time, argparse, difflib, datetime as dt, urllib.request
B = "https://www.federalreserve.gov"
NUM = r"((?: \d+\.\d(?![\d\u2013-]))+)"
def get(url, wait=0, need=None):
    t0 = time.time()
    while True:
        try:
            rq = urllib.request.Request(url + ("?t=%d" % (time.time()*10)), headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
            body = urllib.request.urlopen(rq, timeout=8).read().decode("utf8", "ignore")
            if need is None or need in body: return body, time.time() - t0
        except Exception as e:
            pass
        if time.time() - t0 > wait: return None, time.time() - t0
        time.sleep(0.4)
def flat(t):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
def body(t):
    f = flat(t); i = f.find("Share"); m = re.search(r"For release at [^.]*?(a\.m\.|p\.m\.) E[SD]T", f)
    s = m.end() if m else 0; e = f.find("Implementation Note", s); e = e if e > 0 else f.find("Last Update", s)
    return re.sub(r"^(?:Share|-->|\s)+", "", f[s:e].strip())
def frac(x):
    x = x.strip(); m = re.match(r"(\d+)(?:-(\d)/(\d))?$", x)
    return int(m.group(1)) + (int(m.group(2)) / int(m.group(3)) if m.group(2) else 0)
def sents(b):
    b = re.split(r"Voting (?:for|against) ", b)[0]
    return [s.strip() for s in re.split(r"(?<=[.;])\s+(?=[A-Z])", b) if len(s.strip()) > 20]
def decision(b):
    m = re.search(r"decided to (raise|lower|maintain) the target range for the federal funds rate (?:by [\d/\- ]+ percentage point(?:s)? )?(?:to|at) ([\d/\-]+) to ([\d/\-]+) percent", b)
    return (m.group(1), frac(m.group(2)), frac(m.group(3))) if m else None
def sep(t):
    f = flat(t); i = f.find("Table 1."); f = f[i:f.find("Note: Projections", i)]
    yrs = re.search(r"Median(?: 1)? .*?((?:20\d\d )+)Longer run", f); years = yrs.group(1).split() + ["dlugi okres"] if yrs else []
    out = {}
    for lab, pl in [("Change in real GDP", "PKB"), ("Unemployment rate", "bezrobocie"), ("PCE inflation", "inflacja PCE"), ("Core PCE inflation", "inflacja bazowa PCE"), ("Federal funds rate", "stopa Fed (mediana kropek)")]:
        m = re.search(r"(?<!Core )" + lab + r"(?: \d)?" + NUM + r"(.*?)(\w+) projection" + NUM, f) if lab == "PCE inflation" else re.search(lab + r"(?: \d)?" + NUM + r"(.*?)(\w+) projection" + NUM, f)
        if not m: continue
        n = 4 if lab == "Core PCE inflation" else 5
        now = [float(x) for x in m.group(1).split()][:n]; prev = [float(x) for x in m.group(4).split()][:n]
        out[pl] = (now, prev, m.group(3))
    return years, out
def main():
    a = argparse.ArgumentParser(); a.add_argument("--data", required=True); a.add_argument("--poprz", required=True); a.add_argument("--czekaj", type=float, default=0); a.add_argument("--bez-sep", action="store_true")
    a = a.parse_args(); u = f"{B}/newsevents/pressreleases/monetary{a.data}a.htm"
    t, w = get(u, a.czekaj, need="Committee")
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%H:%M:%S UTC")
    if not t or "decided" not in t: print("BRAK komunikatu pod", u, "po", round(w), "s"); return 1
    b = body(t); d = decision(b); print(f"KOMUNIKAT pobrany {stamp} (czekanie {w:.1f} s)")
    p, _ = get(f"{B}/newsevents/pressreleases/monetary{a.poprz}a.htm", 5, need="Committee"); pb = body(p) if p else ""; pd_ = decision(pb) if pb else None
    word = {"raise": "PODWYZKA", "lower": "OBNIZKA", "maintain": "BEZ ZMIAN"}
    if d:
        ch = f" (poprzednio {pd_[1]:.2f}-{pd_[2]:.2f}%, zmiana {(d[2]-pd_[2])*100:+.0f} pb)" if pd_ else ""
        print(f"DECYZJA: {word[d[0]]}, przedzial {d[1]:.2f}-{d[2]:.2f}%{ch}")
    else: print("DECYZJA: nie rozpoznano zdania o stopach - przeczytaj tekst ponizej")
    vt = re.search(r"by an? (\d+)\s*[–-]\s*(\d+) vote", b); va = re.search(r"(Voting against.*?)(?: For media inquiries|$)", b)
    print("GLOSOWANIE:", f"{vt.group(1)} za, {vt.group(2)} przeciw" if vt else "?", "| PRZECIW:", va.group(1).strip() if va else "brak")
    if pb:
        s1, s2 = sents(pb), sents(b); core = lambda L: L
        sm = difflib.SequenceMatcher(None, core(s1), core(s2), autojunk=False); print("ZMIANY W TEKSCIE wzgledem poprzedniego komunikatu:")
        any_ = False
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal": continue
            any_ = True
            for s in core(s1)[i1:i2]: print("  - BYLO: ", s)
            for s in core(s2)[j1:j2]: print("  + JEST: ", s)
        if not any_: print("  brak zmian w tresci")
    if not a.bez_sep:
        t2, w2 = get(f"{B}/monetarypolicy/fomcprojtabl{a.data}.htm", min(a.czekaj, 120), need="Table 1.")
        if t2:
            years, tab = sep(t2); print(f"PROGNOZY (mediany) pobrane po {w2:.1f} s; lata: {years}")
            for k, (now, prev, nm) in tab.items():
                diff = [f"{x-y:+.1f}" for x, y in zip(now, prev)] if len(now) == len(prev) else "inna liczba lat - porownaj recznie"
                print(f"  {k:28s} teraz {now} | {nm} {prev} | zmiana {diff}")
        else: print("PROGNOZY: brak tabeli (to posiedzenie moze ich nie miec albo strona jeszcze ich nie podala)")
    return 0
if __name__ == "__main__": sys.exit(main())
