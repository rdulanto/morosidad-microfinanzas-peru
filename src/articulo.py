"""Análisis del artículo 2 (ver docs/articulo/diseno.md) con el panel SBS de microfinanzas.

RQ1: ¿volvieron la morosidad y la cartera de alto riesgo al nivel de 2019? Por tipo y por entidad, frente a la banca.
RQ2: ¿anticipa la macro (rezagada) la morosidad? Panel con efectos fijos de entidad, con y sin pandemia.
RQ3: ¿se pronostica a 6 meses mejor que con el método ingenuo? Origen rodante desde enero de 2023.

Se ejecuta después de src/sbs.py y src/download.py:  python src/articulo.py
Escribe data/resultados/articulo/*.csv y resumen.json.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
SALIDA = RAIZ / "data" / "resultados" / "articulo"
PANDEMIA = ("2020-03-01", "2021-12-01")
MACRO = ["desempleo_lima", "pbi_var_anual", "tasa_referencia"]
MEDIDAS = ["morosidad", "alto_riesgo"]


def cargar(incluir_salidas: bool = False) -> pd.DataFrame:
    p = pd.read_csv(RAIZ / "data" / "panel_sbs.csv", parse_dates=["fecha"])
    p = p[~p["dato_sospechoso"]]
    if not incluir_salidas:
        p = p[~p["sale_del_mercado"]]
    return p


def agregado(p: pd.DataFrame) -> pd.DataFrame:
    """Medidas por tipo y mes, ponderadas por cartera (suma de saldos)."""
    g = p.groupby(["tipo", "fecha"])[["vencidos", "judicial", "refinanciados", "total"]].sum()
    g["morosidad"] = (g["vencidos"] + g["judicial"]) / g["total"]
    g["alto_riesgo"] = (g["vencidos"] + g["judicial"] + g["refinanciados"]) / g["total"]
    return g[MEDIDAS].reset_index()


def bootstrap_bloques(x: np.ndarray, y: np.ndarray, B: int = 1000, bloque: int = 6, semilla: int = 1) -> tuple[float, float]:
    """Intervalo de 90% para mean(y) - mean(x) con bootstrap de bloques móviles (series autocorrelacionadas)."""
    rng = np.random.default_rng(semilla)

    def remuestra(s):
        n = len(s)
        k = int(np.ceil(n / bloque))
        inicios = rng.integers(0, max(1, n - bloque + 1), k)
        return np.concatenate([s[i:i + bloque] for i in inicios])[:n]

    d = [remuestra(y).mean() - remuestra(x).mean() for _ in range(B)]
    return tuple(np.percentile(d, [5, 95]))


# ---------------------------------------------------------------- RQ1
def normalizacion(p: pd.DataFrame, bancos: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Últimos 12 meses frente al promedio de 2019, en puntos porcentuales, por tipo y por entidad."""
    fin = p["fecha"].max()
    ini = fin - pd.DateOffset(months=11)
    filas = []
    ag = agregado(p)
    for tipo, g in ag.groupby("tipo"):
        g = g.set_index("fecha")
        for m in MEDIDAS:
            x, y = g.loc[g.index.year == 2019, m].to_numpy() * 100, g.loc[ini:fin, m].to_numpy() * 100
            lo, hi = bootstrap_bloques(x, y)
            filas.append({"nivel": "tipo", "nombre": tipo, "medida": m, "prom_2019": x.mean(),
                          "ult_12m": y.mean(), "dif_pp": y.mean() - x.mean(), "ic_bajo": lo, "ic_alto": hi,
                          "pico": g.loc[g.index >= "2020-01-01", m].max() * 100,
                          "fecha_pico": g.loc[g.index >= "2020-01-01", m].idxmax().strftime("%Y-%m")})
    for col in ["Banca total", "Mibanco", "Compartamos"]:
        s = bancos[col].dropna()
        x, y = s[s.index.year == 2019].to_numpy(), s.iloc[-12:].to_numpy()
        if len(x) == 0:  # Compartamos es banco recién desde 2024 (antes, financiera en el panel SBS)
            continue
        lo, hi = bootstrap_bloques(x, y)
        filas.append({"nivel": "banca (BCRP)", "nombre": col, "medida": "morosidad", "prom_2019": x.mean(),
                      "ult_12m": y.mean(), "dif_pp": y.mean() - x.mean(), "ic_bajo": lo, "ic_alto": hi,
                      "pico": s[s.index >= "2020-01-01"].max(), "fecha_pico": s[s.index >= "2020-01-01"].idxmax().strftime("%Y-%m")})
    tipos = pd.DataFrame(filas)
    ent = []
    for (tipo, e), g in p.groupby(["tipo", "entidad"]):
        g = g.set_index("fecha")
        if (g.index.year == 2019).sum() < 12:
            continue
        for m in MEDIDAS:
            x, y = g.loc[g.index.year == 2019, m].to_numpy() * 100, g.loc[ini:fin, m].dropna().to_numpy() * 100
            if len(y) < 12:  # la entidad salió del mercado antes del último año
                continue
            lo, hi = bootstrap_bloques(x, y)
            ent.append({"tipo": tipo, "entidad": e, "medida": m, "prom_2019": x.mean(), "ult_12m": y.mean(),
                        "dif_pp": y.mean() - x.mean(), "ic_bajo": lo, "ic_alto": hi,
                        "vuelve": "debajo" if hi < 0 else ("encima" if lo > 0 else "igual")})
    return tipos, pd.DataFrame(ent)


# ---------------------------------------------------------------- RQ2
def panel_macro(p: pd.DataFrame, mac: pd.DataFrame, medida: str = "alto_riesgo", rezagos=(3, 6, 12),
                sin_pandemia: bool = False) -> pd.DataFrame:
    """Variación a 12 meses de la medida (pp) contra variaciones a 12 meses de la macro rezagada.

    Efectos fijos de entidad (dummies) y de mes calendario; errores agrupados por entidad. Las diferencias a 12
    meses evitan regresiones espurias entre series en niveles y quitan la estacionalidad."""
    import statsmodels.formula.api as smf
    filas = []
    d0 = p[["fecha", "entidad", medida]].copy()
    d0["y"] = d0.groupby("entidad")[medida].diff(12) * 100
    dm = mac[MACRO].diff(12)
    for r in rezagos:
        x = dm.shift(r).add_suffix("_x").reset_index()
        d = d0.merge(x, on="fecha").dropna()
        if sin_pandemia:
            # se excluyen los meses cuya ventana de 12 meses o cuyo rezago toca la pandemia
            lim_ini = pd.Timestamp(PANDEMIA[0])
            lim_fin = pd.Timestamp(PANDEMIA[1]) + pd.DateOffset(months=12 + r)
            d = d[(d["fecha"] < lim_ini) | (d["fecha"] > lim_fin)]
        d["mes"] = d["fecha"].dt.month
        f = "y ~ " + " + ".join(f"{v}_x" for v in MACRO) + " + C(entidad) + C(mes)"
        m = smf.ols(f, data=d).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d["entidad"])[0]})
        ic = m.conf_int()
        for v in MACRO:
            k = f"{v}_x"
            filas.append({"medida": medida, "rezago": r, "sin_pandemia": sin_pandemia, "variable": v,
                          "coef": m.params[k], "ic_bajo": ic.loc[k, 0], "ic_alto": ic.loc[k, 1],
                          "p_valor": m.pvalues[k], "n": int(m.nobs), "entidades": d["entidad"].nunique(),
                          "r2": m.rsquared})
    return pd.DataFrame(filas)


# ---------------------------------------------------------------- RQ3
def pronostico(p: pd.DataFrame, medida: str = "alto_riesgo", horizonte: int = 6, desde: str = "2023-01-01") -> pd.DataFrame:
    """Error absoluto medio (pp) por entidad y origen: ingenuo, ARIMA(1,1,0) y suavizado amortiguado."""
    from statsmodels.tsa.arima.model import ARIMA
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    filas = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for e, g in p.groupby("entidad"):
            s = g.set_index("fecha")[medida].asfreq("MS").interpolate(limit=2).dropna() * 100
            if len(s[s.index <= desde]) < 36:
                continue
            for corte in pd.date_range(desde, s.index[-1] - pd.DateOffset(months=horizonte), freq="MS"):
                tr = s[:corte]
                te = s[corte + pd.offsets.MonthBegin(1): corte + pd.offsets.MonthBegin(horizonte)].to_numpy()
                if len(te) < horizonte:
                    continue
                f_ing = np.repeat(tr.iloc[-1], horizonte)
                f_ari = ARIMA(tr.to_numpy(), order=(1, 1, 0)).fit().forecast(horizonte)
                f_ets = ExponentialSmoothing(tr.to_numpy(), trend="add", damped_trend=True).fit().forecast(horizonte)
                for nombre, f in (("ingenuo", f_ing), ("arima", f_ari), ("suavizado", f_ets)):
                    filas.append({"entidad": e, "tipo": g["tipo"].iloc[0], "origen": corte, "modelo": nombre,
                                  "mae_pp": float(np.abs(te - f).mean())})
    return pd.DataFrame(filas)


def comparar_con_ingenuo(err: pd.DataFrame) -> pd.DataFrame:
    """Diferencia de MAE frente al ingenuo; prueba tipo Diebold-Mariano con la media por entidad como unidad
    (los orígenes de una misma entidad se solapan, así que no son independientes)."""
    from scipy import stats
    w = err.pivot_table(index=["entidad", "origen"], columns="modelo", values="mae_pp")
    filas = []
    for m in ("arima", "suavizado"):
        dif = (w[m] - w["ingenuo"]).groupby(level="entidad").mean()
        t = stats.ttest_1samp(dif, 0.0)
        filas.append({"modelo": m, "mae_modelo": w[m].mean(), "mae_ingenuo": w["ingenuo"].mean(),
                      "dif_media": dif.mean(), "entidades_mejor": int((dif < 0).sum()), "entidades": len(dif),
                      "p_valor": float(t.pvalue), "pronosticos": int(w[m].notna().sum())})
    return pd.DataFrame(filas)


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    bancos = pd.read_csv(RAW / "morosidad_bancos.csv", parse_dates=["fecha"], index_col="fecha").asfreq("MS")
    mac = pd.read_csv(RAW / "macro.csv", parse_dates=["fecha"], index_col="fecha").asfreq("MS")
    resumen = {}
    for esc, p in (("principal", cargar()), ("con_salidas", cargar(True))):
        agregado(p).to_csv(SALIDA / f"serie_tipo_{esc}.csv", index=False)
        tipos, ent = normalizacion(p, bancos)
        tipos.to_csv(SALIDA / f"normalizacion_tipo_{esc}.csv", index=False)
        ent.to_csv(SALIDA / f"normalizacion_entidad_{esc}.csv", index=False)
        pm = pd.concat([panel_macro(p, mac, m, sin_pandemia=s) for m in MEDIDAS for s in (False, True)])
        pm.to_csv(SALIDA / f"panel_macro_{esc}.csv", index=False)
        resumen[esc] = {"entidades": int(p["entidad"].nunique()), "meses": int(p["fecha"].nunique()),
                        "desde": str(p["fecha"].min().date()), "hasta": str(p["fecha"].max().date())}
    p = cargar()
    for m in MEDIDAS:
        err = pronostico(p, m)
        err.to_csv(SALIDA / f"pronostico_errores_{m}.csv", index=False)
        comparar_con_ingenuo(err).to_csv(SALIDA / f"pronostico_{m}.csv", index=False)
    (SALIDA / "resumen.json").write_text(json.dumps(resumen, indent=2))
    print(json.dumps(resumen, indent=2))


if __name__ == "__main__":
    main()
