#!/usr/bin/env python3
"""Motor del panel. Usa las MISMAS funciones que el artículo (validacion/validacion_articulo.py).
Validación principal: cronológica (entrena con años anteriores, evalúa el siguiente).
Uso: python modelo_ira.py   (evalúa y muestra el pronóstico)"""
import json, sqlite3, sys
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "validacion"))
import validacion_articulo as V

BD = BASE / "datos" / "ira.db"
PANEL = BASE / "resultados" / "panel.json"


def cargar():
    if not BD.exists():
        return V.cargar()
    c = sqlite3.connect(BD); d = pd.read_sql("SELECT * FROM ira_nacional", c); c.close()
    d = d[~d.nota.fillna("").str.lower().str.contains("excluir|verificar")]
    return d.drop_duplicates(["anio", "semana"], keep="last")


def evaluar():
    D = V.construir(cargar()); rng = np.random.default_rng(V.SEED); res = {"h": []}
    for h in V.HORIZ:
        T = V.correr(D, "walk", h); y = f"alerta{h}"
        f = dict(h=h, n=len(T))
        for k, c in [("rf", "p_rf"), ("est", "p_est"), ("log", "p_log"), ("per", "p_pers")]:
            f[k] = float(V.auc(T[y], T[c]))
        V.boot(T, "p_rf", None, y, rng)   # mismo orden aleatorio que el artículo
        for k, c in [("per", "p_pers"), ("est", "p_est"), ("log", "p_log"), ("sin", "p_noest")]:
            f["ic_" + k] = V.boot(T, "p_rf", c, y, rng).tolist()
        cal = V.calibracion(T[y].values, T["p_rf_nb"].values)[0]
        f.update(brier=cal["brier"], brier_ref=cal["brier_ref"], pendiente=cal["pendiente"], intercepto=cal["intercepto"])
        res["h"].append(f)
        if h == 1:
            res.update(n=len(T), mae=float((T.yh1 - T.pred_rf).abs().mean()), base=float((T.yh1 - T.pred_pers).abs().mean()),
                       mae_ic=V.boot_mae(T, rng).tolist(), acc=float(100 * ((T.pred_rf > T.y0) == (T.yh1 > T.y0)).mean()))
            q = np.percentile(np.log(T.yh1 / T.pred_rf), [10, 90]); res["q"] = q.tolist()
    PANEL.parent.mkdir(exist_ok=True); PANEL.write_text(json.dumps(res, indent=1))
    return res


def pronosticar():
    """Pronóstico de casos a 1 semana y probabilidad de alerta a 1-4 semanas."""
    R = json.loads(PANEL.read_text()); d = cargar(); D = V.construir(d)
    u = d.sort_values(["anio", "semana"]).iloc[-1]
    x = D[(D.anio == u.anio) & (D.semana == u.semana)]
    if x.empty or x[V.FEAT].isna().any().any():
        sys.exit("Se necesitan 5 semanas consecutivas del mismo año al final de la serie.")
    probs = []
    for h in V.HORIZ:
        T = V.tabla(D, h)
        clf = RandomForestClassifier(**V.RFP).fit(T[V.FEAT], T[f"alerta{h}"])   # sin balancear: mejor calibrado a 1 semana
        probs.append(float(clf.predict_proba(x[V.FEAT])[0, 1]))
    T = V.tabla(D, 1)
    reg = RandomForestRegressor(**V.RFP).fit(T[V.FEAT], np.log(T.yh1 / T.y0))
    p = float(x.y0.iloc[0] * np.exp(reg.predict(x[V.FEAT])[0]))
    return dict(anio=int(u.anio), semana=int(u.semana) + 1, ultimo=float(x.y0.iloc[0]), p=p,
                lo=p * float(np.exp(R["q"][0])), hi=p * float(np.exp(R["q"][1])),
                p_alerta=probs[0], probs=probs, umbral=float(x.base.iloc[0] * (1 + V.UMBRAL)))


if __name__ == "__main__":
    evaluar(); print(json.dumps(pronosticar(), indent=1))
