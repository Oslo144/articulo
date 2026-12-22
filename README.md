# Cronóstico

Sistema de vigilancia y alerta temprana de **infecciones respiratorias agudas (IRAs) en Bolivia**. Ajusta un modelo *Random Forest* a la serie nacional semanal de casos, pronostica los casos de la semana siguiente y estima la probabilidad de que los casos de una a cuatro semanas adelante superen en más de 10 % el promedio reciente.

El repositorio contiene el panel web, los datos, el código de validación y todo lo necesario para reproducir las tablas y figuras del artículo *Cronóstico: pronóstico y alerta temprana de incrementos semanales de infecciones respiratorias agudas con Random Forest. Validación retrospectiva con datos de vigilancia epidemiológica (2017–2026)*.

> Herramienta de apoyo a la vigilancia. No es una alerta oficial ni sustituye el juicio de los equipos de epidemiología.

## Qué hace

| Función | Descripción |
|---|---|
| Pronóstico de casos | Casos de IRAs de la semana siguiente, con intervalo de predicción del 80 % |
| Alerta temprana | Probabilidad de incremento a 1, 2, 3 y 4 semanas |
| Evaluación | Desempeño del modelo frente a líneas base, con intervalos de confianza y calibración |
| Registro semanal | Formulario para agregar una semana nueva y recalcular el pronóstico |
| Contexto | Comportamiento por departamento, neumonías y virus respiratorios (solo informativos) |

## Cómo funciona

**Datos.** Serie nacional semanal de IRAs sin neumonía de 192 semanas utilizables en cinco años no consecutivos (2017, 2018, 2019, 2024 y 2026). Proviene de los boletines del Ministerio de Salud y Deportes: SNIS-VE (2017–2019 y 2024) y SUIS (2026). La cobertura, las semanas faltantes y la comparabilidad entre fuentes están documentadas en [`docs/DATOS.md`](docs/DATOS.md).

**Variables.** Logaritmo de los casos de la semana actual y de las cuatro anteriores, cambios relativos a una y dos semanas, razón con el promedio de cuatro semanas, tendencia de tres semanas y seno y coseno de la semana epidemiológica. Los rezagos se calculan solo dentro de cada año y nunca cruzan un hueco de la serie.

**Alerta.** Se define cuando los casos de la semana t+h superan en más de 10 % el promedio de las semanas t−2 a t, con h de 1 a 4.

**Modelos comparados.** *Random Forest* frente a persistencia, promedio móvil de tres semanas, regla estacional, regresión logística y regresión *ridge*.

**Validación.** La principal es **cronológica**: se entrena con años anteriores y se evalúa en el siguiente, con exclusión de semanas vecinas. Se complementa con dejar un año fuera. Los intervalos de confianza son del 95 % por *bootstrap* por bloques, y se evalúa la calibración de las probabilidades con puntaje de Brier, pendiente, intercepto y diagramas de fiabilidad.

## Resultados principales

| Medida (validación cronológica) | Random Forest | Referencia |
|---|---|---|
| Error absoluto medio a 1 semana | 6 628 casos | 7 420 con persistencia (−10,7 %) |
| AUC de la alerta a 1, 2, 3 y 4 semanas | 0,76 · 0,75 · 0,81 · 0,81 | 0,61 · 0,58 · 0,56 · 0,58 con persistencia |
| Cobertura del intervalo del 80 % en 2024 y 2026 | 65 % a 68 % | 80 % nominal |

El modelo mejora a la persistencia. Frente a la regla estacional y a la regresión logística las diferencias son pequeñas y sus intervalos incluyen el cero, por lo que **no se demostró que las supere**. Tras la corrección de Holm, la ventaja en alerta sobre la persistencia solo se mantiene a 3 semanas. La calibración es moderada y las probabilidades deben leerse como puntajes orientativos.

## Figuras

**Marco conceptual**

![Marco conceptual](validacion/figuras/fig1.png)

**Flujo del estudio**

![Flujo del estudio](validacion/figuras/fig2.png)

**Serie nacional semanal por año.** Los círculos huecos son semanas excluidas y las cruces, semanas dudosas.

![Serie nacional semanal](validacion/figuras/fig3.png)

**Casos reales, pronóstico a una semana e intervalo del 80 %** en 2024 y 2026.

![Pronóstico a una semana](validacion/figuras/fig4.png)

**AUC de la alerta por horizonte** con intervalos de confianza del 95 %.

![AUC por horizonte](validacion/figuras/fig5.png)

**Calibración de las probabilidades de alerta**, sin balancear y con clases balanceadas.

![Diagramas de fiabilidad](validacion/figuras/fig6.png)

## Ejecutar el panel

Requiere Python 3.10 o superior (reproducido con Python 3.13).

```bash
pip install -r requirements.txt
python app.py
```

Abre `http://127.0.0.1:8000`. La primera vez entrena y evalúa el modelo, lo que tarda alrededor de un minuto. En Windows se puede usar `iniciar.bat` y en Linux o macOS `iniciar.sh`.

Para registrar una semana nueva, usa el formulario «Agregar una semana nueva» del panel: guarda el dato en la base SQLite local (`datos/ira.db`) y recalcula el pronóstico.

## Reproducir el artículo

```bash
cd validacion
python validacion_articulo.py
python analisis_extra.py
python analisis_extra2.py
python analisis_extra3.py
python figuras.py
python figuras_1_2.py
```

Los resultados se guardan en `validacion/resultados/` y las figuras en `validacion/figuras/`. La semilla es fija, por lo que las cifras se reproducen exactamente.

## Pruebas y verificación de datos

```bash
python -m unittest discover tests
python verificar_datos.py
```

Las pruebas comprueban que los rezagos no cruzan huecos de la serie y que la validación cronológica solo usa información del pasado. `verificar_datos.py` regenera [`docs/DATOS.md`](docs/DATOS.md).

## Estructura

```
app.py                  servidor web y base de datos SQLite
modelo_ira.py           entrenamiento, evaluación y pronóstico del panel
verificar_datos.py      cobertura, comparabilidad y comprobación de rezagos
web/                    panel (HTML) e iconos Bootstrap Icons en web/vendor/
datos/                  series de IRAs y datos complementarios
docs/DATOS.md           documentación de fuentes y semanas faltantes
validacion/             código, resultados y figuras del artículo
tests/                  pruebas automáticas
```

## Datos

`datos/ira_nacional_unificado_v2.csv` es la serie usada en el artículo (columnas `anio`, `semana`, `casos_ira`, `fuente`, `nota`). Los demás archivos de `datos/` (neumonías, virus acumulados y series por departamento) alimentan solo las secciones informativas del panel y no intervienen en las cifras del artículo. Son cifras agregadas de boletines públicos, sin información personal.

## Limitaciones

- Cinco años no consecutivos; faltan 2016, 2020 a 2023 y 2025.
- El paso del SNIS-VE al SUIS pudo cambiar la definición operativa del dato.
- El análisis es nacional y no incluye variables meteorológicas ni virológicas.
- Los valores provienen de gráficos y resúmenes de boletines, no de microdatos.

## Licencia

Código bajo licencia MIT (ver [`LICENSE`](LICENSE)). Iconos: [Bootstrap Icons](https://icons.getbootstrap.com/), licencia MIT.

## Autor

Paul Franz Chipana Marquez · Universidad Privada del Valle (UNIVALLE), La Paz, Bolivia.
