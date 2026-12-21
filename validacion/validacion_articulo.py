#!/usr/bin/env python3
"""Validación del artículo Bolivia Salud IA (IRAs, Random Forest).
Reproduce: pronóstico a 1 semana, alerta a 1-4 semanas, líneas base, ablación,
bootstrap por bloques y calibración. Validación PRINCIPAL: cronológica
(walk-forward). Complementaria: dejar un año fuera (LOYO) con purga.
Uso: python validacion_articulo.py   (semilla fija; resultados en resultados/)"""
import json, warnings
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, brier_score_loss
warnings.filterwarnings("ignore")

SEED, UMBRAL, HORIZ, PURGA, B, BLOQUE = 42, 0.10, (1, 2, 3, 4), 5, 1000, 4
BASE = Path(__file__).resolve().parent
CSV = BASE.parent / "datos" / "ira_nacional_unificado_v2.csv"
OUT = BASE / "resultados"; OUT.mkdir(exist_ok=True)
RFP = dict(n_estimators=300, min_samples_leaf=3, max_features=0.6, random_state=SEED, n_jobs=-1)
F_EST = ["semana_sin", "semana_cos"]

def cargar():
    d = pd.read_csv(CSV)
    n = d["nota"].fillna("").str.lower()
    d = d[~(n.str.contains("excluir") | n.str.contains("verificar"))]
    return d.drop_duplicates(["anio", "semana"], keep="last")

def construir(d):
    """Rezagos solo dentro de cada año y con semanas consecutivas (hueco => NaN => fila descartada)."""
    out = []
    for a, g in d.groupby("anio"):
        y = g.set_index("semana")["casos_ira"].reindex(range(1, 53)).astype(float)
        f = pd.DataFrame({"anio": a, "semana": y.index, "y0": y.values})
        for k in range(1, 5): f[f"l{k}"] = y.shift(k).values
        f["lag_idx"] = f["anio"] * 52 + f["semana"]
        for k in range(0, 5): f[f"ll{k}"] = np.log(f["y0"] if k == 0 else f[f"l{k}"])
        f["cr1"] = f.y0 / f.l1 - 1; f["cr2"] = f.y0 / f.l2 - 1
        f["razon4"] = f.y0 / f[["y0", "l1", "l2", "l3"]].mean(axis=1)
        f["tend3"] = np.log(f.y0 / f.l3)
        f["semana_sin"] = np.sin(2 * np.pi * f.semana / 52); f["semana_cos"] = np.cos(2 * np.pi * f.semana / 52)
        base = f[["y0", "l1", "l2"]].mean(axis=1)
        f["base"] = base
        for h in HORIZ:
            yh = y.shift(-h).values
            f[f"yh{h}"] = yh
            f[f"alerta{h}"] = np.where(np.isnan(yh), np.nan, (yh > (1 + UMBRAL) * base).astype(float))
            f[f"sem_obj{h}"] = f.semana + h
        out.append(f)
    return pd.concat(out, ignore_index=True)

FEAT = ["ll0", "ll1", "ll2", "ll3", "ll4", "cr1", "cr2", "razon4", "tend3", "semana_sin", "semana_cos"]
FEAT_NOEST = [c for c in FEAT if c not in F_EST]

def tabla(D, h):
    cols = FEAT + [f"alerta{h}", f"yh{h}", "base", "y0", "l1", "anio", "semana", f"sem_obj{h}", "lag_idx"]
    return D.dropna(subset=cols).reset_index(drop=True)

def particiones(T, esquema):
    anios = sorted(T.anio.unique())
    for a in anios:
        te = T[T.anio == a]
        if esquema == "loyo":
            tr = T[T.anio != a]
            lo, hi = te.lag_idx.min() - PURGA, te.lag_idx.max() + PURGA
            tr = tr[(tr.lag_idx < lo) | (tr.lag_idx > hi)]          # purga de semanas vecinas
        else:
            tr = T[T.anio < a]
            tr = tr[tr.lag_idx < te.lag_idx.min() - PURGA]
        if len(tr) >= 30 and len(te) >= 5: yield a, tr, te

def regla_estacional(tr, te, h):
    out = []
    for s in te[f"sem_obj{h}"]:
        m = tr[(tr[f"sem_obj{h}"] - s).abs() <= 1]
        out.append(m[f"alerta{h}"].mean() if len(m) else tr[f"alerta{h}"].mean())
    return np.array(out)

def correr(D, esquema, h):
    T = tabla(D, h); partes = []
    tgt = f"alerta{h}"
    for a, tr, te in particiones(T, esquema):
        t = te[["anio", "semana", "y0", "l1", "base", f"yh{h}", tgt, "cr1"]].copy()
        # cantidad a 1 semana (log-crecimiento)
        if h == 1:
            reg = RandomForestRegressor(**RFP).fit(tr[FEAT], np.log(tr["yh1"] / tr["y0"]))
            t["pred_rf"] = te.y0 * np.exp(reg.predict(te[FEAT])); t["pred_pers"] = te.y0
            t["pred_mm3"] = te[["y0", "l1", "l2"]].mean(axis=1)
        clf = RandomForestClassifier(**RFP, class_weight="balanced").fit(tr[FEAT], tr[tgt])
        t["p_rf"] = clf.predict_proba(te[FEAT])[:, 1]
        clfu = RandomForestClassifier(**RFP).fit(tr[FEAT], tr[tgt])      # sin balancear (para calibración)
        t["p_rf_nb"] = clfu.predict_proba(te[FEAT])[:, 1]
        cne = RandomForestClassifier(**RFP, class_weight="balanced").fit(tr[FEAT_NOEST], tr[tgt])
        t["p_noest"] = cne.predict_proba(te[FEAT_NOEST])[:, 1]
        lg = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(tr[FEAT], tr[tgt])
        t["p_log"] = lg.predict_proba(te[FEAT])[:, 1]
        t["p_est"] = regla_estacional(tr, te, h)
        t["p_pers"] = te["cr1"].values                                   # persistencia: la tendencia continúa
        partes.append(t)
    return pd.concat(partes, ignore_index=True)

def auc(y, s):
    return roc_auc_score(y, s) if len(np.unique(y)) > 1 else np.nan

def boot(T, fa, fb, y, rng):
    """IC95% de AUC(a)-AUC(b) por bootstrap por bloques de 4 semanas (por año)."""
    idx = [g.index.values for _, g in T.groupby("anio")]
    blocks = []
    for ii in idx:
        blocks += [ii[i:i + BLOQUE] for i in range(0, len(ii), BLOQUE)]
    d = []
    for _ in range(B):
        sel = np.concatenate([blocks[j] for j in rng.integers(0, len(blocks), len(blocks))])
        s = T.loc[sel]
        d.append(auc(s[y], s[fa]) - auc(s[y], s[fb]) if fb else auc(s[y], s[fa]))
    return np.nanpercentile(d, [2.5, 97.5])

def boot_mae(T, rng):
    idx = [g.index.values for _, g in T.groupby("anio")]
    blocks = [ii[i:i + BLOQUE] for ii in idx for i in range(0, len(ii), BLOQUE)]
    e1 = (T.yh1 - T.pred_pers).abs().values; e2 = (T.yh1 - T.pred_rf).abs().values
    d = []
    for _ in range(B):
        sel = np.concatenate([blocks[j] for j in rng.integers(0, len(blocks), len(blocks))])
        d.append(e1[sel].mean() - e2[sel].mean())
    return np.percentile(d, [2.5, 97.5])

def calibracion(y, p, bins=5):
    p = np.clip(p, 1e-4, 1 - 1e-4); lg = np.log(p / (1 - p))
    m = LogisticRegression(C=1e6, max_iter=1000).fit(lg.reshape(-1, 1), y)
    q = pd.qcut(pd.Series(p), bins, duplicates="drop")
    tab = pd.DataFrame({"p": p, "y": y, "q": q}).groupby("q").agg(p_media=("p", "mean"), frec_obs=("y", "mean"), n=("y", "size"))
    return dict(brier=brier_score_loss(y, p), brier_ref=brier_score_loss(y, np.full(len(y), y.mean())),
                pendiente=float(m.coef_[0][0]), intercepto=float(m.intercept_[0]), prev=float(np.mean(y))), tab

def main():
    D = construir(cargar()); rng = np.random.default_rng(SEED); res = {}
    for esq in ("walk", "loyo"):
        R = {}
        for h in HORIZ:
            T = correr(D, esq, h); y = f"alerta{h}"
            fila = dict(n=len(T), prev=float(T[y].mean()))
            for k, c in [("RF", "p_rf"), ("Estacional", "p_est"), ("Logistica", "p_log"), ("RF_sin_est", "p_noest"), ("Persistencia", "p_pers")]:
                fila[f"AUC_{k}"] = auc(T[y], T[c])
            fila["AUC_RF_IC"] = boot(T, "p_rf", None, y, rng).tolist()
            for k, c in [("persist", "p_pers"), ("estacional", "p_est"), ("logistica", "p_log"), ("sin_est", "p_noest")]:
                fila[f"dAUC_vs_{k}"] = fila["AUC_RF"] - fila[f"AUC_{ {'persist':'Persistencia','estacional':'Estacional','logistica':'Logistica','sin_est':'RF_sin_est'}[k]}"]
                fila[f"dAUC_vs_{k}_IC"] = boot(T, "p_rf", c, y, rng).tolist()
            for k, c in [("balanceado", "p_rf"), ("sin_balancear", "p_rf_nb"), ("estacional", "p_est")]:
                cal, tab = calibracion(T[y].values, T[c].values)
                fila[f"cal_{k}"] = cal
                if k != "estacional": tab.to_csv(OUT / f"calibracion_{esq}_h{h}_{k}.csv")
            if h == 1:
                m = lambda c: float((T.yh1 - T[c]).abs().mean())
                fila.update(MAE_RF=m("pred_rf"), MAE_pers=m("pred_pers"), MAE_mm3=m("pred_mm3"))
                fila["MAE_dif"] = fila["MAE_pers"] - fila["MAE_RF"]; fila["MAE_dif_IC"] = boot_mae(T, rng).tolist()
                fila["mejora_pct"] = 100 * fila["MAE_dif"] / fila["MAE_pers"]
                fila["acierto_sentido"] = float(((T.pred_rf > T.y0) == (T.yh1 > T.y0)).mean())
                por = {}
                for a, g in T.groupby("anio"):
                    por[int(a)] = dict(n=len(g), MAE_RF=float((g.yh1 - g.pred_rf).abs().mean()), MAE_pers=float((g.yh1 - g.pred_pers).abs().mean()))
                fila["por_anio"] = por
                T.to_csv(OUT / f"predicciones_{esq}_h1.csv", index=False)
            R[h] = fila
        res[esq] = R
    json.dump(res, open(OUT / "resultados.json", "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float))

if __name__ == "__main__":
    main()
