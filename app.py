import json, sqlite3, threading, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import pandas as pd
import modelo_ira as M

BASE = Path(__file__).resolve().parent
BD, WEB, LOCK = M.BD, BASE / "web" / "index.html", threading.Lock()
con = lambda: sqlite3.connect(BD)


def init_db():
    d, nueva = BASE / "datos", not BD.exists()
    c = con()
    if nueva:
        c.executescript("""CREATE TABLE ira_nacional(anio INTEGER, semana INTEGER, casos_ira INTEGER, fuente TEXT, nota TEXT, PRIMARY KEY(anio, semana));
        CREATE TABLE ira_departamento(anio INTEGER, semana INTEGER, departamento TEXT, casos_ira INTEGER, PRIMARY KEY(anio, semana, departamento));
        CREATE TABLE ira_menores5(anio INTEGER, semana INTEGER, casos INTEGER, PRIMARY KEY(anio, semana));
        CREATE TABLE pronosticos(fecha TEXT DEFAULT CURRENT_TIMESTAMP, anio INTEGER, semana INTEGER, pronostico REAL, lo80 REAL, hi80 REAL, p_alerta REAL);""")
        pd.read_csv(d / "ira_nacional_unificado_v2.csv").to_sql("ira_nacional", c, if_exists="append", index=False)
        x = pd.read_csv(d / "ira_semanal_bolivia_2026.csv"); x = x[x.departamento != "Total Bolivia"]
        x.assign(anio=2026, casos_ira=x.casos_ira.astype(int))[["anio","semana","departamento","casos_ira"]].to_sql("ira_departamento", c, if_exists="append", index=False)
        pd.read_csv(d / "ira_nacional_2024.csv")[["anio","semana","casos_ira_menores5"]].rename(columns={"casos_ira_menores5": "casos"}).to_sql("ira_menores5", c, if_exists="append", index=False)
    c.executescript("""CREATE TABLE IF NOT EXISTS neumonia_nacional(anio INTEGER, semana INTEGER, casos INTEGER, fuente TEXT, nota TEXT, PRIMARY KEY(anio, semana));
    CREATE TABLE IF NOT EXISTS neumonia_departamento(anio INTEGER, semana INTEGER, departamento TEXT, casos INTEGER, PRIMARY KEY(anio, semana, departamento));
    CREATE TABLE IF NOT EXISTS neumonia_menores5(anio INTEGER, semana INTEGER, casos INTEGER, fuente TEXT, PRIMARY KEY(anio, semana));
    CREATE TABLE IF NOT EXISTS virus_acumulado(anio INTEGER, semana_corte INTEGER, departamento TEXT, influenza_a_h3n2 INTEGER, influenza_a_h1n1 INTEGER, vrs INTEGER, influenza_b INTEGER, parainfluenza INTEGER, total INTEGER, fuente TEXT, PRIMARY KEY(anio, semana_corte, departamento));""")
    for tabla, archivo in [("neumonia_nacional", "neumonia_nacional.csv"), ("neumonia_departamento", "neumonia_departamento_2026.csv"),
                           ("neumonia_menores5", "neumonia_menores5_2024.csv"), ("virus_acumulado", "virus_acumulado_2024.csv")]:
        if c.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0] == 0:
            pd.read_csv(d / archivo).to_sql(tabla, c, if_exists="append", index=False)
    c.commit(); c.close()


def entrenar_todo():
    M.evaluar()


def datos():
    c = con()
    n = pd.read_sql("SELECT * FROM ira_nacional", c)
    ok = n[~n.nota.fillna("").str.lower().str.contains("excluir|verificar")]
    a = int(ok.anio.max()); s = ok[ok.anio == a].sort_values("semana"); s = s[s.semana >= s.semana.max() - 21]
    f = M.pronosticar()
    nv = n[(n.anio == f["anio"]) & (n.semana == f["semana"]) & n.nota.fillna("").str.lower().str.contains("fuera del corte")]
    dp = pd.read_sql("SELECT * FROM ira_departamento", c); ad = int(dp.anio.max()); dp = dp[dp.anio == ad]; sd = int(dp.semana.max()); dep = []
    for k, g in dp.groupby("departamento"):
        v = g.set_index("semana").casos_ira; r = v[sd] / v.loc[sd - 7:sd - 1].mean()
        dep.append(dict(d=k, a=int(v[sd]), p=int(v.get(sd - 1, 0)), c=int(v.sum()), r=round(100 * (r - 1), 1), e="alto" if r >= 1.15 else "medio" if r >= 1.05 else "bajo"))
    c.close()
    return dict(anio=a, semana=int(s.semana.max()), w=s.semana.tolist(), y=s.casos_ira.tolist(), f=f, prensa=int(nv.casos_ira.iloc[0]) if len(nv) else None,
                dep=sorted(dep, key=lambda z: -z["r"]), sd=sd, ad=ad, m=json.loads(M.PANEL.read_text()))


def respiratorio():
    c = con()
    nn = pd.read_sql("SELECT * FROM neumonia_nacional ORDER BY anio, semana", c)
    series = {}
    for a, g in nn.groupby("anio"):
        notas = sorted({x for x in g.nota.fillna("") if x})
        series[str(int(a))] = dict(w=g.semana.tolist(), y=g.casos.tolist(), fuente=g.fuente.iloc[0], nota=" · ".join(notas),
                                   validada=not any("no validada" in x for x in notas))
    dp = pd.read_sql("SELECT * FROM neumonia_departamento", c); dep, ad, sd = [], None, None
    if len(dp):
        ad = int(dp.anio.max()); dp = dp[dp.anio == ad]; sd = int(dp.semana.max())
        for k, g in dp.groupby("departamento"):
            v = g.set_index("semana").casos; r = v[sd] / v.loc[sd - 7:sd - 1].mean()
            dep.append(dict(d=k, a=int(v[sd]), p=int(v.get(sd - 1, 0)), r=round(100 * (r - 1), 1)))
    vi = pd.read_sql("SELECT * FROM virus_acumulado", c); virus = None
    if len(vi):
        anio, corte = int(vi.anio.max()), int(vi[vi.anio == vi.anio.max()].semana_corte.max()); v = vi[(vi.anio == anio) & (vi.semana_corte == corte)]
        cols = ["influenza_a_h3n2", "influenza_a_h1n1", "vrs", "influenza_b", "parainfluenza", "total"]
        virus = dict(anio=anio, corte=corte, filas=[dict(d=r.departamento, **{k: int(r[k]) for k in cols}) for _, r in v.sort_values("total", ascending=False).iterrows()],
                     total={k: int(v[k].sum()) for k in cols})
    c.close()
    return dict(neumonia=series, dep=sorted(dep, key=lambda z: -z["r"]), ad=ad, sd=sd, virus=virus)


def agregar(b):
    a, w, y = int(b["anio"]), int(b["semana"]), int(b["casos"])
    if not (2010 <= a <= 2100 and 1 <= w <= 53 and 1000 <= y <= 1000000):
        raise ValueError("Valores fuera de rango (semana 1-53, casos 1.000-1.000.000).")
    with LOCK:
        c = con(); c.execute("INSERT OR REPLACE INTO ira_nacional VALUES(?,?,?,?,?)", (a, w, y, "Ingreso manual (panel)", "")); c.commit(); c.close()
        entrenar_todo(); d = datos(); f = d["f"]
        c = con(); c.execute("INSERT INTO pronosticos(anio,semana,pronostico,lo80,hi80,p_alerta) VALUES(?,?,?,?,?,?)", (f["anio"], f["semana"], f["p"], f["lo"], f["hi"], f["p_alerta"])); c.commit(); c.close()
    return d


class H(BaseHTTPRequestHandler):
    def _s(self, code, body, ct="application/json; charset=utf-8"):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path == "/api/datos":
            try: self._s(200, json.dumps(datos(), ensure_ascii=False))
            except BaseException as e: self._s(500, json.dumps({"error": str(e)}))
        elif self.path == "/api/respiratorio":
            try: self._s(200, json.dumps(respiratorio(), ensure_ascii=False))
            except BaseException as e: self._s(500, json.dumps({"error": str(e)}))
        elif self.path in ("/", "/index.html"): self._s(200, WEB.read_bytes(), "text/html; charset=utf-8")
        elif self.path.startswith("/vendor/"):
            raiz = (WEB.parent / "vendor").resolve()
            f = (raiz / self.path.split("?")[0][8:]).resolve()
            tipos = {".css": "text/css", ".woff2": "font/woff2", ".woff": "font/woff"}
            if raiz in f.parents and f.is_file() and f.suffix in tipos: self._s(200, f.read_bytes(), tipos[f.suffix])
            else: self._s(404, "{}")
        else: self._s(404, "{}")

    def do_POST(self):
        try:
            b = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            self._s(200, json.dumps(agregar(b), ensure_ascii=False))
        except BaseException as e: self._s(400, json.dumps({"error": str(e)}))

    def log_message(self, *a): pass


if __name__ == "__main__":
    init_db()
    if not M.PANEL.exists():
        print("Primera ejecución: entrenando y evaluando el modelo (puede tardar 1 minuto)...")
        entrenar_todo()
    print("Panel listo en http://127.0.0.1:8000  (Ctrl+C para cerrar)")
    threading.Timer(1, lambda: webbrowser.open("http://127.0.0.1:8000")).start()
    ThreadingHTTPServer(("127.0.0.1", 8000), H).serve_forever()
