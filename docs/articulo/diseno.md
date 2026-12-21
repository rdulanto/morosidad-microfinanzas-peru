# Artículo 2 · Diseño del estudio (etapa 2)

Estado: borrador para revisión de Ricardo, 21/12/2026. Manuscrito en español, revista Scopus Q3/Q4 o SciELO, envío en marzo de 2027.

## Título de trabajo

*¿Se normalizó la morosidad de las microfinanzas peruanas? Evidencia de un panel de 20 entidades, 2018–2026*

## Preguntas de investigación

- **RQ1.** ¿Volvieron la morosidad y la cartera de alto riesgo de cajas municipales, cajas rurales y financieras a su nivel de 2019, y cómo se compara con la banca (Mibanco, Compartamos y banca total, BCRP)?
- **RQ2.** ¿Anticipa el ciclo macro (desempleo de Lima, PBI, tasa de referencia) la morosidad de cada entidad, y cambia la relación si se excluye la pandemia (marzo 2020 a diciembre 2021)?
- **RQ3.** ¿Pronostican los modelos de series de tiempo y de panel la morosidad a 6 meses mejor que el método ingenuo (repetir el último dato)?

## Datos

- SBS, cuadros C-1207, C-2207 y B-3219, enero 2018 a octubre 2026 (`src/sbs.py`, `fuente_sbs.md`). Muestra principal: 20 entidades que siguen activas.
- BCRP: morosidad de bancos y variables macro (`src/download.py`), ya descargadas.

## Métodos

| Pregunta | Método | Detalle |
| --- | --- | --- |
| RQ1 | Trayectorias y prueba de nivel | Morosidad y alto riesgo ponderados por cartera, por tipo; diferencia entre 2019 y los últimos 12 meses por entidad, con intervalos por bootstrap de bloques; brecha frente a la banca |
| RQ2 | Panel con efectos fijos de entidad | Morosidad (t) contra macro rezagada 3, 6 y 12 meses; errores agrupados por entidad (Driscoll-Kraay como prueba); con y sin pandemia |
| RQ3 | Origen rodante | Pronósticos a 6 meses desde enero 2023: ingenuo, ARIMA por entidad, panel con macro rezagada; MAE y prueba de Diebold-Mariano frente al ingenuo |

## Sensibilidad

1. Incluir las 12 entidades que salen del mercado.
2. Morosidad simple en lugar de alto riesgo, y viceversa.
3. Sin ponderar por cartera.
4. Excluir las cajas rurales (solo 4 en la muestra principal).

## Límites

Datos agregados por entidad, no por deudor. Las reprogramaciones de 2020–2021 cambian lo que mide la morosidad contable, por eso se reporta también la cartera de alto riesgo. Las fusiones y conversiones cambian la composición de cada tipo de entidad. Las relaciones con la macro son asociaciones.

## Siguiente etapa

Etapa 3: correr RQ1–RQ3 con la muestra principal y las sensibilidades, y verificar las referencias por DOI (Espinoza Ipanaque 2025, Quispe Mamani et al. 2022 y Noriega et al. 2025 ya están en `vacio.md`).
