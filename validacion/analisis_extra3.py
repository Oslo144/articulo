#!/usr/bin/env python3
"""Análisis adicionales atendiendo observaciones de revisión:
 (1) líneas base de casos con componente estacional y lineal (deriva estacional, ridge);
 (2) valores p directos del bootstrap por bloques (sin aproximar desde el IC) con Holm;
 (3) IC95 % por bootstrap por bloques de Brier, pendiente e intercepto (validación cronológica).
Requiere validacion_articulo.py. Resultados: resultados/extras3.json"""
import json
import numpy as np, pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import brier_score_loss
import validacion_articulo as V

B, rng, res = V.B, np.random.default_rng(V.SEED), {}
D = V.construir(V.cargar())

def bloques(T):
    return [g.index.values[i:i + V.BLOQUE] for _, g in T.groupby("anio") for i in range(0, len(g), V.BLOQUE)]

def remuestra(bl):
    return np.concatenate([bl[j] for j in rng.integers(0, len(bl), len(bl))])

def pval(d):
    d = np.asarray(d); d = d[~np.isnan(d)]
    return float(min(1.0, 2 * (min((d <= 0).sum(), (d >= 0).sum()) + 1) / (len(d) + 1)))

def holm(ps):
    ps = np.array(ps); o = np.argsort(ps); adj = np.empty(len(ps)); run = 0
    for r, i in enumerate(o):
        run = max(run, (len(ps) - r) * ps[i]); adj[i] = min(1, run)
    return adj.tolist()

# (1) casos a 1 semana: líneas base estacional y lineal
T1 = V.tabla(D, 1); rows = []
for a, tr, te in V.particiones(T1, "walk"):
    t = te[["anio", "semana", "y0", "yh1"]].copy(); g = np.log(tr.yh1 / tr.y0)
    rf = V.RandomForestRegressor(**V.RFP).fit(tr[V.FEAT], g); t["rf"] = te.y0 * np.exp(rf.predict(te[V.FEAT]))
    lin = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 20))).fit(tr[V.FEAT], g)
    t["ridge"] = te.y0 * np.exp(lin.predict(te[V.FEAT]))
    est = [np.log(m.yh1 / m.y0).mean() if len(m) else g.mean()
           for m in (tr[(tr.sem_obj1 - s).abs() <= 1] for s in te.sem_obj1)]
    t["estacional"] = te.y0.values * np.exp(est); t["persistencia"] = te.y0
    rows.append(t)
P = pd.concat(rows, ignore_index=True); bl = bloques(P)
E = {k: (P.yh1 - P[k]).abs().values for k in ["rf", "ridge", "estacional", "persistencia"]}
casos = {k: dict(MAE=float(v.mean()), RMSE=float(np.sqrt(((P.yh1 - P[k]) ** 2).mean())),
                 MAPE=float((np.abs(P.yh1 - P[k]) / P.yh1).mean() * 100)) for k, v in E.items()}
for b in ("ridge", "estacional"):
    d = [E[b][s].mean() - E["rf"][s].mean() for s in (remuestra(bl) for _ in range(B))]
    casos[b].update(dif_vs_RF=float(E[b].mean() - E["rf"].mean()), IC=np.percentile(d, [2.5, 97.5]).tolist(), p=pval(d))
res["casos_h1_walk"] = casos

# (2) valores p directos + (3) calibración con IC
comp = {"persist": "p_pers", "estacional": "p_est", "logistica": "p_log", "sin_est": "p_noest"}
pv = {k: [] for k in comp}; cal = {}
for h in V.HORIZ:
    T = V.correr(D, "walk", h); y = f"alerta{h}"; bl = bloques(T)
    ds = {k: [] for k in comp}; cb = {"balanceado": [], "sin_balancear": []}
    for _ in range(B):
        s = T.loc[remuestra(bl)]; ys = s[y].values
        if len(np.unique(ys)) < 2: continue
        a = V.auc(ys, s.p_rf)
        for k, c in comp.items(): ds[k].append(a - V.auc(ys, s[c]))
        for k, c in (("balanceado", "p_rf"), ("sin_balancear", "p_rf_nb")):
            r = V.calibracion(ys, s[c].values)[0]; cb[k].append([r["brier"], r["pendiente"], r["intercepto"]])
    for k in comp:
        pv[k].append(dict(d=float(np.mean(ds[k])), p=pval(ds[k])))
    cal[h] = {}
    for k, c in (("balanceado", "p_rf"), ("sin_balancear", "p_rf_nb")):
        pt = V.calibracion(T[y].values, T[c].values)[0]; arr = np.array(cb[k])
        cal[h][k] = {n: dict(est=pt[n], ic=np.percentile(arr[:, i], [2.5, 97.5]).tolist())
                     for i, n in enumerate(("brier", "pendiente", "intercepto"))}
for k in comp:
    for e, a in zip(pv[k], holm([e["p"] for e in pv[k]])): e["p_holm"] = a
res["p_bootstrap_walk"] = pv; res["calibracion_ic_walk"] = cal
json.dump(res, open(V.OUT / "extras3.json", "w"), indent=1, default=float)
print(json.dumps(res, indent=1, default=float))
