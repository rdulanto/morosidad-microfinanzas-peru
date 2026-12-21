"""Panel mensual de morosidad por entidad de microfinanzas con los boletines públicos de la SBS.

Fuente: SBS, Información Estadística del Sistema Financiero, cuadros "Créditos Directos según Situación":
  C-1207 cajas municipales, C-2207 cajas rurales, B-3219 empresas financieras.
URL: https://intranet2.sbs.gob.pe/estadistica/financiera/{año}/{Mes}/{cuadro}-{mm}{año}.XLS
Los XLS se guardan en data/raw/sbs/ (no se versionan); el panel en data/panel_sbs.csv.

Morosidad = (vencidos + en cobranza judicial) / créditos directos totales, la definición de la SBS
(cartera atrasada). Alto riesgo = (atrasada + refinanciados y reestructurados) / créditos directos totales. Uso:  python src/sbs.py [año_inicio]
"""
from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw" / "sbs"
URL = "https://intranet2.sbs.gob.pe/estadistica/financiera/{a}/{mes}/{cuadro}-{ab}{a}.XLS"
CUADROS = {"C-1207": "Caja municipal", "C-2207": "Caja rural", "B-3219": "Financiera"}
NOMBRES = {"Finaciera TFC S.A.": "Financiera TFC S.A."}  # errata de la SBS en algunos meses
MESES = [("Enero", "en"), ("Febrero", "fe"), ("Marzo", "ma"), ("Abril", "ab"), ("Mayo", "my"), ("Junio", "jn"),
         ("Julio", "jl"), ("Agosto", "ag"), ("Setiembre", "se"), ("Octubre", "oc"), ("Noviembre", "no"),
         ("Diciembre", "di")]


def bajar(cuadro: str, a: int, m: int) -> Path | None:
    """Descarga un cuadro; None si la SBS aún no lo publica (404)."""
    mes, ab = MESES[m - 1]
    destino = RAW / f"{cuadro}-{a}-{m:02d}.xls"
    if destino.exists():
        return destino
    for i in range(3):
        try:
            with urllib.request.urlopen(URL.format(a=a, mes=mes, cuadro=cuadro, ab=ab), timeout=60) as r:
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(r.read())
                return destino
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(3 * (i + 1))
        except OSError:
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"No se pudo descargar {cuadro} {a}-{m:02d}")


def _texto(v) -> str:
    return " ".join(str(v).split()).lower() if isinstance(v, str) else ""


def leer(ruta: Path) -> pd.DataFrame:
    """Lee un cuadro de créditos según situación: una fila por entidad, sin la fila de total.

    Busca las columnas por su encabezado (Vencidos, Cobranza Judicial, Total) en vez de suponer posiciones,
    porque el formato cambia entre años."""
    d = pd.read_excel(ruta, header=None)
    fila_h = next(i for i in range(min(15, len(d))) if _texto(d.iat[i, 0]).startswith("empresa"))
    cab = [_texto(" ".join(str(x) for x in d.iloc[fila_h:fila_h + 2, j] if isinstance(x, str))) for j in range(d.shape[1])]
    col = {}
    refin = [j for j, t in enumerate(cab) if ("refinanc" in t or "reestruct" in t) and "judicial" not in t
             and "vencid" not in t and j > 0]
    for j, t in enumerate(cab):
        if j in refin:
            continue
        if "vencid" in t and "vencidos" not in col:
            col["vencidos"] = j
        elif "judicial" in t and "judicial" not in col:
            col["judicial"] = j
        elif t.startswith("total") and "total" not in col:
            col["total"] = j
    if len(col) < 3:
        raise ValueError(f"{ruta.name}: no encuentro columnas {col}")
    filas = []
    for i in range(fila_h + 1, len(d)):
        nombre = d.iat[i, 0]
        if not isinstance(nombre, str) or not nombre.strip():
            continue
        if _texto(nombre).startswith(("total", "nota", "fuente", "*", "(")):
            if _texto(nombre).startswith("total"):
                break
            continue
        try:
            v = {k: float(d.iat[i, j]) for k, j in col.items()}
            v["refinanciados"] = sum(float(d.iat[i, j]) for j in refin if pd.notna(d.iat[i, j]))
        except (TypeError, ValueError):
            continue
        filas.append({"entidad": " ".join(nombre.split()), **v})
    return pd.DataFrame(filas)


def panel(desde: int = 2018, hasta: int = 2026) -> pd.DataFrame:
    partes = []
    for cuadro, tipo in CUADROS.items():
        for a in range(desde, hasta + 1):
            for m in range(1, 13):
                ruta = bajar(cuadro, a, m)
                if ruta is None:
                    continue
                t = leer(ruta)
                partes.append(t.assign(tipo=tipo, fecha=pd.Timestamp(a, m, 1)))
    p = pd.concat(partes, ignore_index=True)
    p["entidad"] = p["entidad"].str.replace(r"\*+$", "", regex=True).str.strip().replace(NOMBRES)
    p = p[p["total"] > 0].sort_values(["tipo", "entidad", "fecha"]).reset_index(drop=True)
    p["morosidad"] = (p["vencidos"] + p["judicial"]) / p["total"]
    # Cartera de alto riesgo (SBS): atrasada + refinanciada y reestructurada. Capta el deterioro que las
    # reprogramaciones de 2020-2021 sacaron de la morosidad contable (decisión de Ricardo, 21/12/2026).
    p["alto_riesgo"] = (p["vencidos"] + p["judicial"] + p["refinanciados"]) / p["total"]
    # Entidades que salen del mercado (liquidadas, absorbidas o convertidas) antes del último mes: la muestra
    # principal las excluye (decisión de Ricardo, 21/12/2026); quedan en el archivo para la sensibilidad.
    ultimo = p.groupby("entidad")["fecha"].transform("max")
    p["sale_del_mercado"] = ultimo < p["fecha"].max()
    # Errores de publicación: un mes en que la cartera total cae a menos de la mitad de la de sus vecinos
    # (p. ej., Proempresa en junio de 2019 aparece con vigentes en cero). Se marca y no se usa.
    vecinos = p.groupby("entidad")["total"].transform(lambda s: s.rolling(5, center=True, min_periods=3).median())
    p["dato_sospechoso"] = p["total"] < 0.5 * vecinos
    p.loc[p["dato_sospechoso"], ["morosidad", "alto_riesgo"]] = float("nan")
    return p[["fecha", "tipo", "entidad", "vencidos", "judicial", "refinanciados", "total", "morosidad",
              "alto_riesgo", "sale_del_mercado", "dato_sospechoso"]]


if __name__ == "__main__":
    desde = int(sys.argv[1]) if len(sys.argv) > 1 else 2018
    p = panel(desde)
    p.to_csv(RAIZ / "data" / "panel_sbs.csv", index=False)
    print(p.groupby("tipo").agg(entidades=("entidad", "nunique"), meses=("fecha", "nunique"),
                                desde=("fecha", "min"), hasta=("fecha", "max")))
