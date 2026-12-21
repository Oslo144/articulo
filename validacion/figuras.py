import json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 10, "axes.grid": True, "grid.alpha": .25})
OUT = "resultados"; import os; F = "figuras/"; os.makedirs(F, exist_ok=True)
E = json.load(open(f"{OUT}/extras.json")); P = pd.read_csv(f"{OUT}/predicciones_walk_h1.csv")
P["res"] = np.log(P.yh1 / P.pred_rf)
# Fig 4: cronológica 2024 y 2026 con IC80 de residuos de años previos
from matplotlib.ticker import MaxNLocator
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
for a_, a in zip(ax, (2024, 2026)):
    prev = P[P.anio < a].res; q10, q90 = np.percentile(prev, [10, 90]); g = P[P.anio == a]; w = g.semana + 1
    a_.fill_between(w, g.pred_rf * np.exp(q10) / 1e3, g.pred_rf * np.exp(q90) / 1e3, color="#9fb0d0", alpha=.45, label="Intervalo 80 %")
    a_.plot(w, g.yh1 / 1e3, "k.-", label="Real"); a_.plot(w, g.pred_rf / 1e3, color="#c0392b", label="Random Forest")
    a_.plot(w, g.y0 / 1e3, "--", color="gray", label="Persistencia")
    a_.set_title(str(a), fontweight="bold"); a_.set_xlabel("Semana epidemiológica"); a_.set_ylabel("Casos de IRAs (miles)")
    a_.xaxis.set_major_locator(MaxNLocator(integer=True))
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=4, frameon=False)
plt.tight_layout(rect=(0, 0, 1, .93)); plt.savefig(F + "fig4.png", dpi=200); plt.close()
# Fig 5: AUC con IC (cronológica)
A = E["auc_ic_walk"]; mods = [("Random Forest", "k", "o"), ("Regresión logística", "#1f4e9c", "s"), ("Regla estacional", "#c0392b", "^"), ("Persistencia", "gray", "D")]
fig, ax = plt.subplots(figsize=(8, 3.6))
for j, (m, c, mk) in enumerate(mods):
    for i, h in enumerate("1234"):
        v = A[h][m]; x = i + (j - 1.5) * .15
        ax.errorbar(x, v["auc"], yerr=[[v["auc"] - v["ic"][0]], [v["ic"][1] - v["auc"]]], fmt=mk, color=c, capsize=3, ms=5, label=m if i == 0 else None)
ax.axhline(.5, ls="--", color="k", lw=.8); ax.text(3.38, .515, "azar", ha="right", fontsize=8)
ax.set_xticks(range(4)); ax.set_xticklabels([f"a {k} semana{'s' if k > 1 else ''}" for k in range(1, 5)])
ax.set_ylabel("AUC (IC 95 %)"); ax.set_ylim(.4, 1.0); ax.legend(ncol=4, loc="upper center", frameon=False, fontsize=8.5, bbox_to_anchor=(.5, 1.13))
plt.tight_layout(); plt.savefig(F + "fig5.png", dpi=200); plt.close()
# Fig 6: calibración (cronológica), RF sin balancear y balanceado
fig, ax = plt.subplots(1, 2, figsize=(8, 3.6), sharey=True)
cols = ["#1f4e9c", "#c0392b", "#2e7d32", "#8e6bbf"]
for a_, k, t in zip(ax, ("sin_balancear", "balanceado"), ("RF sin balancear clases", "RF con clases balanceadas")):
    for h, c in zip(range(1, 5), cols):
        tab = pd.read_csv(f"{OUT}/calibracion_walk_h{h}_{k}.csv")
        a_.plot(tab.p_media, tab.frec_obs, "o-", color=c, ms=4, label=f"{h} sem.")
    a_.plot([0, 1], [0, 1], "k--", lw=.8); a_.set_title(t, fontsize=10); a_.set_xlabel("Probabilidad pronosticada (media por grupo)")
    a_.set_xlim(0, 1); a_.set_ylim(0, 1)
ax[0].set_ylabel("Frecuencia observada de alerta"); ax[0].legend(frameon=False, fontsize=8, title="Horizonte", title_fontsize=8)
plt.tight_layout(); plt.savefig(F + "fig6.png", dpi=200); plt.close()

# Fig 3: serie por año; círculos = excluidas, cruces = dudosas/revisadas
import validacion_articulo as V
D0 = pd.read_csv(V.CSV); ok = V.cargar()
plt.figure(figsize=(8, 4.2))
for a, c, ls in zip((2017, 2018, 2019, 2024, 2026), ("k", "#555", "#999", "#c0392b", "#1f4e9c"), ("-", "--", "-.", "-", "-")):
    s = ok[ok.anio == a].set_index("semana").casos_ira.reindex(range(1, 53)) / 1e3
    plt.plot(s.index, s, color=c, ls=ls, label=str(a))
    t = D0[D0.anio == a]; ex = t[~t.index.isin(ok.index)]; du = t[t.index.isin(ok.index) & t.nota.notna()]
    plt.plot(ex.semana, ex.casos_ira / 1e3, "o", mfc="none", color=c); plt.plot(du.semana, du.casos_ira / 1e3, "x", color=c)
plt.xlabel("Semana epidemiológica"); plt.ylabel("Casos de IRAs (miles)"); plt.legend(ncol=5, frameon=False)
plt.tight_layout(); plt.savefig(F + "fig3.png", dpi=200); plt.close()
