#!/usr/bin/env python3
"""Análisis complementarios del artículo: sensibilidad, importancia de variables,
intervalos de predicción (cobertura), inferencia aproximada con Holm, F1 y pronóstico SE41/2026.
Requiere validacion_articulo.py en la misma carpeta."""
import json
import numpy as np, pandas as pd
from scipy.stats import norm
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
import validacion_articulo as V

OUT = V.OUT
res = {}
D0 = V.cargar()

# 1. Sensibilidad al umbral (cronológica)
sens = {}
for u in (0.05, 0.10, 0.15, 0.20):
    V.UMBRAL = u; D = V.construir(D0)
    sens[u] = {h: float(V.auc(*[(lambda T: (T[f"alerta{h}"], T["p_rf"]))(V.correr(D, "walk", h))][0])) for h in (1, 3)}
V.UMBRAL = 0.10
res["sens_umbral_walk"] = sens

# 2. Excluir semanas con nota de revisión/errata/dudosa (2018: SE 3, 4, 28, 31, 34, 44, 47)
marc = D0[(D0.anio == 2018) & D0.semana.isin([3, 4, 28, 31, 34, 44, 47])].index
Dx = V.construir(D0.drop(marc))
res["sin_dudosas_walk"] = {h: float(V.auc(*(lambda T: (T[f"alerta{h}"], T["p_rf"]))(V.correr(Dx, "walk", h)))) for h in V.HORIZ}

D = V.construir(D0)
# 3. F1 / precisión / sensibilidad con umbral 0.5 (cronológica)
f1 = {}
for h in V.HORIZ:
    T = V.correr(D, "walk", h); y = T[f"alerta{h}"].values
    def met(pred):
        tp = ((pred == 1) & (y == 1)).sum(); fp = ((pred == 1) & (y == 0)).sum(); fn = ((pred == 0) & (y == 1)).sum()
        p = tp / (tp + fp) if tp + fp else np.nan; r = tp / (tp + fn) if tp + fn else np.nan
        return dict(precision=p, sensibilidad=r, F1=2 * p * r / (p + r) if p + r else np.nan)
    f1[h] = dict(RF=met((T.p_rf >= .5).astype(int).values), persistencia=met((T.cr1 > V.UMBRAL).astype(int).values),
                 siempre=met(np.ones(len(y), int)))
res["f1_walk"] = f1

# 4. Intervalos 80 % en cronológica: residuos log de años previos; sentido; inferencia aproximada
P = pd.read_csv(OUT / "predicciones_walk_h1.csv"); P["res"] = np.log(P.yh1 / P.pred_rf)
cob = {}
for a in sorted(P.anio.unique()):
    prev = P[P.anio < a].res
    if len(prev) < 20: continue
    q10, q90 = np.percentile(prev, [10, 90]); g = P[P.anio == a]
    cob[int(a)] = float(((g.yh1 >= g.pred_rf * np.exp(q10)) & (g.yh1 <= g.pred_rf * np.exp(q90))).mean() * 100)
res["cobertura_ic80_walk"] = cob
up = (P.yh1 > P.y0)
res["sentido"] = dict(RF=float(((P.pred_rf > P.y0) == up).mean()), persistencia=float(((P.cr1 > 0) == up).mean()),
                      mm3=float(((P.pred_mm3 > P.y0) == up).mean()), mayoritaria=float(max(up.mean(), 1 - up.mean())))
res["MAPE"] = dict(RF=float((np.abs(P.yh1 - P.pred_rf) / P.yh1).mean() * 100), pers=float((np.abs(P.yh1 - P.y0) / P.yh1).mean() * 100),
                   mm3=float((np.abs(P.yh1 - P.pred_mm3) / P.yh1).mean() * 100))
res["RMSE"] = dict(RF=float(np.sqrt(((P.yh1 - P.pred_rf) ** 2).mean())), pers=float(np.sqrt(((P.yh1 - P.y0) ** 2).mean())),
                   mm3=float(np.sqrt(((P.yh1 - P.pred_mm3) ** 2).mean())))

R = json.load(open(OUT / "resultados.json"))["walk"]
inf = {}
for k in ("persist", "estacional", "logistica", "sin_est"):
    z = []
    for h in V.HORIZ:
        d = R[str(h)][f"dAUC_vs_{k}"]; lo, hi = R[str(h)][f"dAUC_vs_{k}_IC"]; se = (hi - lo) / 3.92
        z.append((d / se, 2 * (1 - norm.cdf(abs(d / se)))))
    ps = np.array([p for _, p in z]); order = np.argsort(ps); adj = np.empty(4); run = 0
    for rank, i in enumerate(order):
        run = max(run, (4 - rank) * ps[i]); adj[i] = min(1, run)
    inf[k] = [dict(z=float(z[i][0]), p=float(z[i][1]), p_holm=float(adj[i])) for i in range(4)]
res["inferencia_walk"] = inf

# 5. AUC con IC de cada modelo (cronológica) para la figura
rng = np.random.default_rng(V.SEED); aucs = {}
for h in V.HORIZ:
    T = V.correr(D, "walk", h); y = f"alerta{h}"
    aucs[h] = {n: dict(auc=float(V.auc(T[y], T[c])), ic=V.boot(T, c, None, y, rng).tolist())
               for n, c in [("Random Forest", "p_rf"), ("Regresión logística", "p_log"), ("Regla estacional", "p_est"), ("Persistencia", "p_pers")]}
res["auc_ic_walk"] = aucs

# 6. Importancia de variables (ajuste con todos los datos)
T1 = V.tabla(D, 1); T3 = V.tabla(D, 3)
reg = RandomForestRegressor(**V.RFP).fit(T1[V.FEAT], np.log(T1.yh1 / T1.y0))
clf = RandomForestClassifier(**V.RFP, class_weight="balanced").fit(T3[V.FEAT], T3["alerta3"])
res["imp_cantidad"] = dict(sorted(zip(V.FEAT, map(float, reg.feature_importances_)), key=lambda x: -x[1]))
res["imp_alerta3"] = dict(sorted(zip(V.FEAT, map(float, clf.feature_importances_)), key=lambda x: -x[1]))

# 7. Pronóstico SE41/2026 con datos hasta SE40
fila = D[(D.anio == 2026) & (D.semana == 40)]
res_all = np.log(P.yh1 / P.pred_rf); q10, q90 = np.percentile(res_all, [10, 90])
pred = float(fila.y0.values[0] * np.exp(reg.predict(fila[V.FEAT])[0]))
clf1 = RandomForestClassifier(**V.RFP, class_weight="balanced").fit(T1[V.FEAT], T1["alerta1"])
clf1n = RandomForestClassifier(**V.RFP).fit(T1[V.FEAT], T1["alerta1"])
res["se41"] = dict(pred=pred, lo=pred * float(np.exp(q10)), hi=pred * float(np.exp(q90)),
                   p_alerta_balanceado=float(clf1.predict_proba(fila[V.FEAT])[0, 1]), p_alerta_sin_balancear=float(clf1n.predict_proba(fila[V.FEAT])[0, 1]),
                   y40=float(fila.y0.values[0]), umbral_alerta=float(fila.base.values[0] * 1.10), prensa=93732)
json.dump(res, open(OUT / "extras.json", "w"), indent=1, default=float)
print(json.dumps(res, indent=1, default=float))
