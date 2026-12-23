"""Figura 1 del artículo 2: cartera de alto riesgo y morosidad por tipo de entidad frente a la banca, 2018-2026."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
ART = RAIZ / "data" / "resultados" / "articulo"
COLORES = {"Caja municipal": "#257de0", "Caja rural": "#f47230", "Financiera": "#00b894"}

plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e6e6", "axes.edgecolor": "#9c9c9c", "legend.frameon": False})


def fig1():
    s = pd.read_csv(ART / "serie_tipo_principal.csv", parse_dates=["fecha"])
    b = pd.read_csv(RAIZ / "data" / "raw" / "morosidad_bancos.csv", parse_dates=["fecha"])
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    for ax, m, titulo in zip(axs, ["alto_riesgo", "morosidad"], ["a. Cartera de alto riesgo", "b. Morosidad (cartera atrasada)"]):
        ax.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2021-12-01"), color="#f0f0f0", lw=0)
        for t, c in COLORES.items():
            d = s[s["tipo"] == t]
            ax.plot(d["fecha"], d[m] * 100, color=c, lw=2, label=t)
        if m == "morosidad":
            ax.plot(b["fecha"], b["Banca total"], color="#9c9c9c", lw=1.4, ls="--", label="Banca total (BCRP)")
            ax.plot(b["fecha"], b["Mibanco"], color="#666666", lw=1.4, ls=":", label="Mibanco (BCRP)")
        ax.set_title(titulo, loc="left", fontsize=9)
        ax.set_ylim(0, None)
    axs[0].set_ylabel("% de los créditos directos")
    h, l = axs[1].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, fontsize=8, bbox_to_anchor=(0.5, -0.08))
    fig.text(0.01, -0.13, "Zona gris: pandemia (mar 2020 a dic 2021). Fuente: SBS (20 entidades activas) y BCRP.", fontsize=7, color="#666666")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(RAIZ / "docs" / "articulo" / "figuras" / f"fig1_series.{ext}", dpi=300, bbox_inches="tight")


if __name__ == "__main__":
    fig1()
