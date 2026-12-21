#!/usr/bin/env python3
"""Genera docs/DATOS.md: fuentes, semanas faltantes, comparabilidad SNIS-VE/SUIS y rezagos."""
import sys
from pathlib import Path
import pandas as pd
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "validacion"))
import validacion_articulo as V


def rezagos_invalidos(d, D):
    """Filas usadas cuyos rezagos t-4..t no existen en el mismo año (debe ser 0)."""
    hay = set(zip(d.anio, d.semana))
    u = D.dropna(subset=V.FEAT)
    return sum(any((a, s - k) not in hay for k in range(5)) for a, s in zip(u.anio, u.semana))


def rangos(s):
    out = []
    for w in sorted(s):
        if out and w == out[-1][1] + 1: out[-1][1] = w
        else: out.append([w, w])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in out) or "ninguna"


def informe():
    todo = pd.read_csv(V.CSV); d = V.cargar(); D = V.construir(d)
    L = ["# Datos: fuentes, cobertura y comparabilidad", "", "Generado con `python verificar_datos.py`.",
         "SNIS-VE: 2017-2019 y 2024. SUIS: 2026. No hay datos de 2016, 2020-2023 ni 2025.", "",
         "## Cobertura por año", "| Año | Semanas | Faltantes dentro del tramo | Excluidas | Útiles | Filas con rezagos completos |", "|---|---|---|---|---|---|"]
    for a, g in todo.groupby("anio"):
        ok = d[d.anio == a].semana; w = g.semana
        L.append(f"| {a} | SE {rangos(w)} | {rangos(set(range(w.min(), w.max() + 1)) - set(w))} | "
                 f"{rangos(set(w) - set(ok))} | {len(ok)} | {len(D[D.anio == a].dropna(subset=V.FEAT))} |")
    L += ["", "## Fuente de cada registro (tal como figura en el CSV)"]
    L += [f"- {a}: {f} ({len(g)} semanas)" for (a, f), g in todo.groupby(["anio", "fuente"])]
    L += ["", "## Semanas con nota"] + [f"- {r.anio} SE{r.semana}: {r.nota}" for r in todo.dropna(subset=["nota"]).itertuples()]
    c = d[d.semana.between(19, 40) & d.anio.isin([2017, 2018, 2019, 2026])].groupby("anio").casos_ira.agg(["count", "mean"])
    L += ["", "## Comparabilidad SNIS-VE / SUIS (media semanal, SE 19-40)", "| Año | n | Media |", "|---|---|---|"]
    L += [f"| {a} | {int(r['count'])} | {r['mean']:,.0f} |" for a, r in c.iterrows()]
    L += ["", "La media de 2026 (SUIS) queda dentro del rango de los años SNIS-VE. Esto **no demuestra** que la definición "
          "operativa del dato sea idéntica; es una limitación. La repetición sin 2026 está en `validacion/analisis_extra2.py`.",
          "", "## Rezagos en series discontinuas",
          "Los rezagos se calculan solo dentro de cada año, sobre una rejilla de semanas: un hueco produce un vacío y la fila se descarta.",
          f"Comprobación: **{rezagos_invalidos(d, D)} filas** usan rezagos que cruzan un hueco o un cambio de año.",
          "Consecuencia: como rezagos y horizontes no cruzan el cambio de año, no se evalúan las transiciones diciembre-enero.",
          "", "## Procedencia de los valores",
          "Los valores provienen de boletines publicados (gráficos de canal endémico en 2017, 2019 y 2024; resumen semanal en 2018; "
          "boletines SUIS en 2026), no de una base de microdatos; pueden contener errores de transcripción. Las semanas con discrepancia "
          "se contrastaron con las variaciones porcentuales publicadas (ver notas). No se pudo confirmar que la definición de caso del SUIS sea idéntica a la del SNIS-VE."]
    (BASE / "docs" / "DATOS.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    informe(); print("docs/DATOS.md generado")
