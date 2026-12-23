# Artículo 2 · Hallazgos (etapa 3, primera corrida)

Corrida del 23/12/2026 con `src/articulo.py`. Muestra principal: 20 entidades activas, enero 2018 a octubre 2026. Las cifras salen de `data/resultados/articulo/`. Borrador para revisión de Ricardo.

## RQ1. ¿Se normalizó?

Últimos 12 meses (nov 2025 a oct 2026) frente al promedio de 2019, en puntos porcentuales, con intervalo de 90% por bootstrap de bloques (`normalizacion_tipo_principal.csv`):

| | Alto riesgo 2019 | Últimos 12 m | Diferencia (IC 90%) | Pico desde 2020 |
| --- | --- | --- | --- | --- |
| Cajas municipales | 7.28% | 6.95% | −0.34 (−0.68 a −0.08) | 8.72% en ago 2024 |
| Cajas rurales | 12.09% | 8.66% | −3.42 (−4.51 a −2.33) | 24.34% en mar 2021 |
| Financieras | 6.35% | 6.28% | −0.07 (−0.41 a 0.23) | 10.66% en abr 2024 |

- **Sí volvió, pero el pico no fue la pandemia.** En cajas municipales y financieras, la cartera de alto riesgo tocó su máximo en **2024**, no en 2020–2021. Las reprogramaciones contuvieron la morosidad en la pandemia y el deterioro apareció después.
- Por entidad: 11 de 16 con datos completos están por debajo de 2019, 4 por encima (CMAC Huancayo, CMAC Maynas, CMAC Piura y Financiera Confianza) y 1 igual.
- Banca total: morosidad de 3.08% en 2019 y 3.03% en los últimos 12 meses; Mibanco bajó 1.32 puntos.

## RQ2. ¿La macro la anticipa?

Panel con efectos fijos de entidad y de mes, variaciones a 12 meses, errores agrupados por entidad (`panel_macro_principal.csv`), alto riesgo:

- Con todo el periodo, un punto más de desempleo en Lima se asocia a +0.21 puntos de alto riesgo 6 meses después (IC 95%: 0.08 a 0.33) y a +0.19 a 12 meses.
- **Sin la pandemia, el desempleo deja de ser significativo** (12 meses: 0.43, IC −0.03 a 0.88) y gana la **tasa de referencia del BCRP**: +0.47 puntos por punto de tasa a 12 meses (IC 0.24 a 0.71). Es coherente con un deterioro de 2023–2024 que vino del costo del crédito más que del empleo.

## RQ3. ¿Se puede pronosticar a 6 meses?

680 pronósticos (17 entidades, orígenes desde enero 2023), alto riesgo (`pronostico_alto_riesgo.csv`): ARIMA(1,1,0) tiene un error medio de 0.787 puntos frente a 0.801 del ingenuo, mejora en 8 de 17 entidades y la diferencia no es significativa (p = 0.21). El suavizado exponencial es peor que el ingenuo. Con la morosidad simple pasa lo mismo.

## Para la discusión

1. **Mensaje central (aprobado por Ricardo el 23/12/2026):** "el golpe fue 2024". La normalización no es "volver tras la pandemia", sino un segundo ciclo de deterioro en 2024 asociado a la tasa de interés.
2. La sensibilidad con las 32 entidades está en los archivos `*_con_salidas.csv`; falta resumirla.

## Notas de datos

- La API del BCRP respondió 403 el 23/12/2026; se usaron las series bancarias ya descargadas (hasta septiembre 2026).
- Compartamos es banco recién desde 2024; antes figura como financiera en el panel SBS, así que no se compara con 2019 como banco.

## Figura

`figuras/fig1_series.png`: alto riesgo y morosidad por tipo, con la banca como referencia.
