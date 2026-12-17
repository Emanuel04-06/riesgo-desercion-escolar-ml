"""Aplicación web - Caso 5: Riesgo de deserción y atraso escolar (MINEDU - SIAGIE).
Ejecutar:  streamlit run app.py
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
MODELS = ROOT / "models"
st.set_page_config(page_title="Riesgo de deserción escolar | Caso 5", page_icon="🎓", layout="wide")


@st.cache_resource
def cargar_modelos():
    meta = json.loads((MODELS / "metadata.json").read_text(encoding="utf-8"))
    archivos = {"Random Forest": "random_forest", "Arbol de Decision": "arbol_de_decision", "KNN": "knn"}
    return {k: joblib.load(MODELS / f"{v}.joblib") for k, v in archivos.items()}, meta


modelos, meta = cargar_modelos()
NUM, CAT = meta["features"]["num"], meta["features"]["cat"]
UMB = meta["umbrales"]

st.title("🎓 Predicción de riesgo de deserción y atraso escolar")
st.caption("Caso 5 · Datos abiertos MINEDU (SIAGIE) – Matriculación y Trayectoria Estudiantil 2023→2024 · "
           "KNN vs. Árbol de Decisión vs. Random Forest")

tab1, tab2, tab3, tab4 = st.tabs(["🔮 Predecir un colegio", "📄 Predicción por lote (CSV)",
                                  "📊 Comparativo de modelos", "⚠️ Robustez"])


def predecir(df: pd.DataFrame, nombre: str):
    p = modelos[nombre].predict_proba(df[NUM + CAT])[:, 1]
    return p, (p >= UMB[nombre]).astype(int)


def validar(row: dict):
    alertas = []
    if row["edad_promedio"] is not None and not (5 <= row["edad_promedio"] <= 20):
        alertas.append("La edad promedio está fuera del rango observado en Primaria/Secundaria (5–20 años).")
    if row["matricula_2024"] > 2000:
        alertas.append("Matrícula muy superior al máximo observado: el modelo está extrapolando.")
    for c in NUM:
        if c.startswith("pct_") and row[c] is not None and row[c] > 1:
            alertas.append(f"{c} > 100%: posible error de unidades.")
    return alertas


with tab1:
    st.subheader("Datos del servicio educativo")
    st.write("Ingresa los indicadores del **año anterior (2023)** y la matrícula actual. "
             "El modelo estima si el colegio tendrá **riesgo alto** en el año en curso "
             f"(tasa de retiro ≥ {meta['umbrales_target']['retiro']:.0%} o atraso escolar ≥ "
             f"{meta['umbrales_target']['atraso']:.0%}).")
    c1, c2, c3 = st.columns(3)
    with c1:
        nivel = st.selectbox("Nivel", ["Primaria", "Secundaria"])
        gestion = st.selectbox("Gestión", meta["gestion"])
        mat23 = st.number_input("Matrícula año anterior", 0, 5000, 120)
        mat24 = st.number_input("Matrícula año actual", 10, 5000, 115)
    with c2:
        edad = st.number_input("Edad promedio de estudiantes (años)", 0.0, 60.0, 9.0 if nivel == "Primaria" else 14.0, 0.1)
        atraso = st.slider("% de estudiantes con atraso escolar (año anterior)", 0.0, 100.0, 5.0, 0.5)
        retiro = st.slider("% de estudiantes retirados (año anterior)", 0.0, 100.0, 1.0, 0.5)
        desap = st.slider("% desaprobados (año anterior)", 0.0, 100.0, 3.0, 0.5)
    with c3:
        recup = st.slider("% que requiere recuperación", 0.0, 100.0, 1.0, 0.5)
        mujer = st.slider("% mujeres", 0.0, 100.0, 50.0, 0.5)
        disc = st.slider("% con discapacidad", 0.0, 100.0, 1.0, 0.5)
        extr = st.slider("% extranjeros", 0.0, 100.0, 1.0, 0.5)
        sindni = st.slider("% sin DNI", 0.0, 100.0, 1.0, 0.5)

    row = {"matricula_2024": mat24, "matricula_2023": mat23 if mat23 > 0 else np.nan,
           "var_matricula": (mat24 - mat23) / mat23 if mat23 > 0 else np.nan, "edad_promedio": edad,
           "pct_mujer": mujer / 100, "pct_discapacidad": disc / 100, "pct_extranjeros": extr / 100,
           "pct_sin_dni": sindni / 100, "pct_desaprobado": desap / 100, "pct_recuperacion": recup / 100,
           "pct_retiro_prev": retiro / 100, "pct_atraso_prev": atraso / 100,
           "gestion": gestion, "nivel": nivel}
    df1 = pd.DataFrame([row])
    for a in validar(row):
        st.warning(a)

    st.divider()
    cols = st.columns(3)
    for col, nombre in zip(cols, ["Random Forest", "Arbol de Decision", "KNN"]):
        p, yhat = predecir(df1, nombre)
        with col:
            etiqueta = "🔴 RIESGO ALTO" if yhat[0] else "🟢 Riesgo bajo"
            st.metric(nombre + (" ⭐ (recomendado)" if nombre == "Random Forest" else ""), etiqueta,
                      f"probabilidad {p[0]:.1%} (umbral {UMB[nombre]:.2f})", delta_color="off")
    st.info("Random Forest es el modelo recomendado para producción (ver pestaña Comparativo). "
            "El Árbol de Decisión se muestra como modelo auditable y KNN como referencia.")

with tab2:
    st.subheader("Predicción masiva")
    st.write("Sube un CSV con las columnas: " + ", ".join(f"`{c}`" for c in NUM + CAT) +
             ". Los porcentajes deben ir como proporción (0–1). Se permiten celdas vacías (se imputan).")
    plantilla = pd.DataFrame([{k: (v if not isinstance(v, float) or not np.isnan(v) else "") for k, v in row.items()}])
    st.download_button("Descargar plantilla CSV", plantilla.to_csv(index=False), "plantilla.csv", "text/csv")
    f = st.file_uploader("CSV de colegios", type="csv")
    modelo_lote = st.selectbox("Modelo", list(modelos), key="ml")
    if f is not None:
        dfl = pd.read_csv(f)
        faltan = [c for c in NUM + CAT if c not in dfl.columns]
        if faltan:
            st.error(f"Faltan columnas: {faltan}")
        else:
            p, yhat = predecir(dfl, modelo_lote)
            dfl["prob_riesgo"] = p.round(4)
            dfl["riesgo_alto"] = yhat
            st.success(f"{int(yhat.sum())} de {len(dfl)} colegios clasificados con riesgo alto.")
            st.dataframe(dfl.sort_values("prob_riesgo", ascending=False), width="stretch")
            st.download_button("Descargar resultados", dfl.to_csv(index=False), "predicciones.csv", "text/csv")

with tab3:
    st.subheader("Cuadro comparativo de rendimiento sistémico (conjunto de prueba)")
    res = pd.DataFrame(meta["resultados"]).T
    cols_show = ["Accuracy", "Precision", "Recall", "F1", "AUC", "t_entrenamiento_s", "t_inferencia_s",
                 "Explicabilidad", "umbral"]
    st.dataframe(res[cols_show], width="stretch")
    st.subheader("Giro de ingeniería: efecto del escalado en KNN")
    st.dataframe(pd.DataFrame(meta["giro"]).T, width="stretch")
    img = ROOT / "outputs" / "figures"
    for nm in ["knn_escalado.png", "matrices_confusion.png", "importancia_rf.png"]:
        if (img / nm).exists():
            st.image(str(img / nm))

with tab4:
    st.subheader(f"Simulación de fallas en producción (variable principal: {meta['variable_principal']})")
    pert = meta["perturbacion"]
    tabla = pd.DataFrame({e: {m: v["F1"] for m, v in r.items()} for e, r in pert.items()}).T
    st.dataframe(tabla.style.background_gradient(cmap="RdYlGn", vmin=0, vmax=1), width="stretch")
    if (ROOT / "outputs" / "figures" / "perturbacion.png").exists():
        st.image(str(ROOT / "outputs" / "figures" / "perturbacion.png"))
    st.markdown("**Prueba tú mismo:** en la pestaña *Predecir un colegio* ingresa una edad de 35 años o "
                "un atraso de 100% y observa cómo cambian (o no) las predicciones de cada modelo.")

st.caption("Proyecto académico. Las predicciones son orientativas para priorizar intervenciones; "
           "no deben usarse para sancionar ni estigmatizar a instituciones educativas.")
