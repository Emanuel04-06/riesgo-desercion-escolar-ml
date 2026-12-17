# Caso 5 – Riesgo de deserción y atraso escolar (MINEDU · SIAGIE)

Aplicación de Machine Learning que predice qué servicios educativos (Primaria y Secundaria) tendrán **riesgo alto de deserción o atraso escolar** el año siguiente, comparando **KNN vs. Árbol de Decisión vs. Random Forest**.

- **Datos:** [Matriculación y Trayectoria Estudiantil 2021-2024 – MINEDU](https://www.datosabiertos.gob.pe/dataset/matriculaci%C3%B3n-y-trayectoria-estudiantil-2021-2024)
- **Diseño:** indicadores 2023 → riesgo 2024 (tasa de retiro ≥ 3% o atraso ≥ 10%)
- **App web:** `streamlit run app.py`

## Estructura
| Ruta | Contenido |
|---|---|
| `app.py` | Aplicación Streamlit (predicción individual, por lote, comparativo, robustez) |
| `src/pipeline.py` | Fase 1–3: preprocesamiento, entrenamiento, escalado, perturbación |
| `src/informe.py` | Genera el informe Word |
| `models/` | Modelos entrenados (`.joblib`) y metadatos |
| `outputs/` | Figuras y `reporte.json` con todas las métricas |
| `data/dataset_modelo.csv` | Dataset consolidado por colegio |

## Reproducir
```bash
pip install -r requirements.txt
# descargar los CSV 2023 y 2024 en data_raw/
python src/pipeline.py
streamlit run app.py
```
