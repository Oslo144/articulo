# Cronóstico

Panel local de vigilancia y pronóstico de infecciones respiratorias agudas (IRAs) en Bolivia con Random Forest.

## Ejecutar (reproducido con Python 3.13 y las versiones fijas de requirements.txt)
    pip install -r requirements.txt
    python app.py          # http://127.0.0.1:8000 (la primera vez tarda 1-2 minutos)

## Reproducir el artículo
    cd validacion
    python validacion_articulo.py && python analisis_extra.py && python analisis_extra2.py && python analisis_extra3.py && python figuras.py && python figuras_1_2.py

## Correcciones cuantitativas atendidas
| Observación | Dónde se atiende |
|---|---|
| Documentar SNIS-VE/SUIS y semanas faltantes | `docs/DATOS.md` |
| Verificar comparabilidad y rezagos en series discontinuas | `docs/DATOS.md`, `tests/`, `validacion/analisis_extra2.py` |
| Entregar datos y código | `datos/`, `validacion/`, código del panel |
| Priorizar validación cronológica | Principal en el panel y el artículo; LOYO solo complementaria |
| Moderar superioridad frente a modelos estacionales | Ver "Alcance"; tabla de AUC del panel; líneas base estacional y ridge para casos y valores p directos del bootstrap con Holm en `validacion/analisis_extra3.py` |
| Evaluar calibración | Brier, pendiente e intercepto, con IC95 % por bootstrap por bloques (`validacion/analisis_extra3.py`, `validacion/resultados/`) |

## Alcance de los resultados
En validación cronológica, el Random Forest reduce el MAE a 1 semana 10,7 % frente a la persistencia y la supera en alerta
desde las 2 semanas según el intervalo de confianza (tras la corrección de Holm, solo a 3 semanas). **No se demostró que supere** a la regla estacional ni a la regresión logística.
La calibración es moderada y la cobertura del intervalo del 80 % fue menor a la nominal en 2024 y 2026.
Herramienta de apoyo; no es una alerta oficial.

## Contenido de `datos/`
`ira_nacional_unificado_v2.csv` es la serie usada en el artículo (columnas: anio, semana, casos_ira, fuente, nota).
Los demás CSV (neumonía, virus acumulado, serie 2026 por departamento y archivos por año) son insumos y material
del panel; **no** se usan en las cifras del artículo.

## Licencia
Código bajo licencia MIT (ver `LICENSE`). Los datos son cifras agregadas de boletines públicos del Ministerio de Salud y Deportes.

## Pruebas
    python -m unittest discover tests

Fuentes de datos: boletines del Ministerio de Salud y Deportes de Bolivia (SNIS-VE y SUIS). Datos agregados, sin información personal.
