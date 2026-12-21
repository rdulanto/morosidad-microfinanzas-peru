# Artículo 2 · Fuente SBS confirmada (etapa 2, primera parte)

Estado: 19/12/2026. Borrador para revisión de Ricardo.

## Qué se descarga

Boletines mensuales públicos de la SBS (Información Estadística del Sistema Financiero), cuadro "Créditos Directos según Situación", uno por tipo de entidad:

| Cuadro | Tipo de entidad | Entidades en el panel |
| --- | --- | --- |
| C-1207 | Cajas municipales | 11 |
| C-2207 | Cajas rurales | 8 |
| B-3219 | Empresas financieras | 13 |

URL: `https://intranet2.sbs.gob.pe/estadistica/financiera/{año}/{Mes}/{cuadro}-{mm}{año}.XLS`. Cobertura: enero de 2018 a octubre de 2026 (106 meses). Entre 20 y 28 entidades por mes, porque hay fusiones, liquidaciones y entidades nuevas en el periodo. El código es `src/sbs.py` y el resultado `data/panel_sbs.csv`.

**Morosidad** = (créditos vencidos + en cobranza judicial) / créditos directos totales, la cartera atrasada que define la SBS.

## Control de calidad

- Las columnas se ubican por su encabezado y no por su posición, porque el formato cambia entre años.
- Se eliminan los meses con cartera total en cero (por ejemplo, Amérika Financiera desde que dejó de colocar).
- Un error de publicación detectado: Financiera Proempresa en junio de 2019 aparece con créditos vigentes en cero, lo que daría una morosidad de 74%. Se marca como `dato_sospechoso` y no se usa.
- CRAC Sipán llega a morosidades de 50% a 90% entre 2020 y 2021, antes de salir del mercado. Es un dato real; el diseño debe decidir si se excluye a las entidades en liquidación.

## Primera mirada (morosidad agregada de cada tipo)

| Mes | Cajas municipales | Cajas rurales | Financieras |
| --- | --- | --- | --- |
| Dic 2019 | 6.7% | 7.8% | 4.6% |
| Dic 2020 | 5.0% | 8.5% | 10.8% |
| Dic 2023 | 5.7% | 6.1% | 6.8% |
| Dic 2025 | 5.5% | 6.2% | 4.5% |
| Oct 2026 | 5.0% | 5.9% | 4.6% |

Las cajas municipales bajaron en 2020 por las reprogramaciones (la morosidad contable no refleja todo el deterioro), mientras que las financieras saltaron a 10.8%. Esa diferencia en el momento del golpe es material para el diseño.

## Decisiones de Ricardo (21/12/2026)

1. **Sí:** la muestra principal excluye a las entidades que salen del mercado antes de octubre de 2026 (liquidadas, absorbidas o convertidas en banco). Quedan 20 entidades: 10 cajas municipales, 4 cajas rurales y 6 financieras. Las 12 que salen se usan en una prueba de sensibilidad. Campo `sale_del_mercado`.
2. **Sí:** además de la morosidad se usa la **cartera de alto riesgo** = (vencidos + judicial + refinanciados y reestructurados) / créditos directos. Campo `alto_riesgo`.

Muestra principal, agregado por tipo:

| Mes | CM morosidad | CM alto riesgo | CR morosidad | CR alto riesgo | Fin. morosidad | Fin. alto riesgo |
| --- | --- | --- | --- | --- | --- | --- |
| Dic 2019 | 5.6% | 7.0% | 13.0% | 14.3% | 4.3% | 5.7% |
| Dic 2020 | 4.3% | 6.1% | 11.3% | 14.4% | 5.9% | 7.6% |
| Dic 2021 | 4.3% | 6.3% | 8.0% | 12.8% | 5.4% | 7.8% |
| Dic 2023 | 5.0% | 7.5% | 6.2% | 9.7% | 6.2% | 8.4% |
| Oct 2026 | 5.0% | 6.4% | 5.9% | 8.7% | 4.6% | 5.8% |

Las cajas rurales de la muestra principal son solo 4, así que sus cifras agregadas dependen mucho de una o dos entidades (Los Andes e Incasur).
