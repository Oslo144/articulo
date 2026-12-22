# Datos: fuentes, cobertura y comparabilidad

Generado con `python verificar_datos.py`.
SNIS-VE: 2017-2019 y 2024. SUIS: 2026. No hay datos de 2016, 2020-2023 ni 2025.

## Cobertura por año
| Año | Semanas | Faltantes dentro del tramo | Excluidas | Útiles | Filas con rezagos completos |
|---|---|---|---|---|---|
| 2017 | SE 1-50 | ninguna | ninguna | 50 | 46 |
| 2018 | SE 3-4, 7-52 | 5-6 | ninguna | 48 | 42 |
| 2019 | SE 1-45 | ninguna | 44-45 | 43 | 39 |
| 2024 | SE 1-27 | ninguna | ninguna | 27 | 23 |
| 2026 | SE 8-9, 19-41 | 10-18 | 41 | 24 | 18 |

## Fuente de cada registro (tal como figura en el CSV)
- 2017: Parte epidemiologico anio 11 SE50 (grafico canal endemico, IRAs sin neumonia) (50 semanas)
- 2018: Parte epidemiologico anio 12 (resumen semanal) (48 semanas)
- 2019: Parte epidemiologico anio 13 SE45 (grafico canal endemico) (45 semanas)
- 2024: Boletin epidemiologico SE27/2024 (canal endemico) (27 semanas)
- 2026: Boletin 9/2026 (comparativo) (2 semanas)
- 2026: Boletin Epidemiologico N.41 (SE41, 11 al 17 de octubre de 2026; SUIS) (1 semanas)
- 2026: Boletines SE19-40/2026 (SUIS) (22 semanas)

## Semanas con nota
- 2018 SE3: tomado de parte SE04
- 2018 SE4: tomado de parte SE04
- 2018 SE28: revisado en boletin SE29 (inicial 85636)
- 2018 SE31: revisado en boletin SE32 (inicial 66933)
- 2018 SE34: boletin SE34 trae errata (9.631); valor tomado de SE35
- 2018 SE44: dudoso: SE45 reporta +28,2% pero 55.062->76.675 es +39%
- 2018 SE47: boletin SE47 trae 63.306 (errata); 67.306 coincide con -4,5% y con SE48
- 2019 SE44: reporte parcial (Potosi y Oruro sin reportar); excluir
- 2019 SE45: reporte parcial (Potosi y Oruro sin reportar); excluir
- 2026 SE41: provisional; fuera del corte de validacion (SE40); excluir

## Comparabilidad SNIS-VE / SUIS (media semanal, SE 19-40)
| Año | n | Media |
|---|---|---|
| 2017 | 22 | 75,704 |
| 2018 | 22 | 81,147 |
| 2019 | 22 | 74,340 |
| 2026 | 22 | 71,968 |

La media de 2026 (SUIS) queda dentro del rango de los años SNIS-VE. Esto **no demuestra** que la definición operativa del dato sea idéntica; es una limitación. La repetición sin 2026 está en `validacion/analisis_extra2.py`.

## Rezagos en series discontinuas
Los rezagos se calculan solo dentro de cada año, sobre una rejilla de semanas: un hueco produce un vacío y la fila se descarta.
Comprobación: **0 filas** usan rezagos que cruzan un hueco o un cambio de año.
Consecuencia: como rezagos y horizontes no cruzan el cambio de año, no se evalúan las transiciones diciembre-enero.

## Procedencia de los valores
Los valores provienen de boletines publicados (gráficos de canal endémico en 2017, 2019 y 2024; resumen semanal en 2018; boletines SUIS en 2026), no de una base de microdatos; pueden contener errores de transcripción. Las semanas con discrepancia se contrastaron con las variaciones porcentuales publicadas (ver notas). No se pudo confirmar que la definición de caso del SUIS sea idéntica a la del SNIS-VE.
