"""Comparabilidad SNIS-VE vs SUIS: niveles por semana comunes y sensibilidad sin 2026."""
import json, numpy as np, pandas as pd
import validacion_articulo as V
D0 = V.cargar(); res = {}
# estadísticos de la Tabla 1
t = D0.groupby("anio").casos_ira.agg(["count", "mean", "min", "max"]); res["tabla1"] = t.round(0).to_dict("index")
# niveles en semanas comunes SE 19-40 (disponibles en 2017, 2018, 2019 y 2026)
c = D0[(D0.semana >= 19) & (D0.semana <= 40) & D0.anio.isin([2017, 2018, 2019, 2026])]
res["media_SE19_40"] = c.groupby("anio").casos_ira.mean().round(0).to_dict()
res["n_SE19_40"] = c.groupby("anio").casos_ira.count().to_dict()
# sensibilidad: sin 2026 (todo SNIS-VE)
D = V.construir(D0[D0.anio != 2026]); s = {}
for esq in ("walk", "loyo"):
    s[esq] = {}
    for h in V.HORIZ:
        T = V.correr(D, esq, h); y = f"alerta{h}"; f = dict(n=len(T), AUC_RF=float(V.auc(T[y], T.p_rf)), AUC_est=float(V.auc(T[y], T.p_est)), AUC_pers=float(V.auc(T[y], T.p_pers)))
        if h == 1: f.update(MAE_RF=float((T.yh1 - T.pred_rf).abs().mean()), MAE_pers=float((T.yh1 - T.pred_pers).abs().mean()))
        s[esq][h] = f
res["sin_2026"] = s
json.dump(res, open(V.OUT / "extras2.json", "w"), indent=1, default=float); print(json.dumps(res, indent=1, default=float))
