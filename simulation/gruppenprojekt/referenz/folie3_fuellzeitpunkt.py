import sys, json, statistics as st, math
from dataclasses import replace

from gruppenprojekt.referenz import des
from gruppenprojekt.modell.szenarien import EMPFEHLUNG
N = 400
out = {}
for name, p in (("ist", des.Parameter()), ("empfehlung", EMPFEHLUNG)):
    d12 = [des.Simulation(s, p).run()["kosten"]["schicht_db"] for s in range(1, N + 1)]
    d11 = [des.Simulation(s, replace(p, fuell_min=11.0)).run()["kosten"]["schicht_db"] for s in range(1, N + 1)]
    diff = [b - a for a, b in zip(d12, d11)]
    m, h = st.fmean(diff), 1.96 * st.stdev(diff) / math.sqrt(N)
    out[name] = dict(db12=st.fmean(d12), db11=st.fmean(d11), delta=m, ki=h, rel=m / st.fmean(d12) * 100)
    print(name, {k: round(v, 3) for k, v in out[name].items()})
json.dump(out, open('gruppenprojekt/referenz/ergebnisse/folie3-fuellzeitpunkt.json', 'w'), indent=1)
