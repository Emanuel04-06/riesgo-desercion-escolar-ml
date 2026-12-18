"""Aplicación web - Caso 5: Riesgo de deserción y atraso escolar (MINEDU - SIAGIE).
Ejecutar:  streamlit run app.py
"""
import json
from pathlib import Path

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
MODELS = ROOT / "models"
st.set_page_config(page_title="Riesgo de deserción escolar | Caso 5", page_icon=":material/school:",
                   layout="wide")

# ----------------------------------------------------------------- tema (claro / oscuro)
TEMA = st.context.theme.type or "dark"
OSCURO = TEMA == "dark"
T = (dict(panel="#141C2F", borde="#222C44", tab="#AEB8CC", tab_sel="#A9C4FF", sel_bg="rgba(91,141,239,.18)",
          hover="rgba(255,255,255,.04)", sub="#93A0B8", grid="#24304A", dom="#3A4763", eje="#AEB8CC",
          texto="#E5E9F2", celda="#141C2F")
     if OSCURO else
     dict(panel="#FFFFFF", borde="#D9E0EC", tab="#4B5870", tab_sel="#1E4FB8", sel_bg="rgba(47,111,228,.12)",
          hover="rgba(15,23,42,.04)", sub="#5B6780", grid="#E3E8F1", dom="#C5CEDD", eje="#4B5870",
          texto="#0F172A", celda="#EEF2F8"))
CLAVE_TEMA = "'stActiveTheme-' + window.location.pathname + '-v2'"

# Primera visita: el tema por defecto es oscuro (si el usuario no eligió otro).
st.html(f"""<script>
(function() {{ const k = {CLAVE_TEMA};
  const v = localStorage.getItem(k);
  if (!v || v === '"System"') {{ localStorage.setItem(k, JSON.stringify('Dark'));
    if ({'false' if OSCURO else 'true'}) window.location.reload(); }} }})();
</script>""", unsafe_allow_javascript=True)

# ----------------------------------------------------------------- estilos
st.html(f"""
<style>
.block-container {{padding-top: 3.6rem; padding-bottom: 1rem; max-width: 1400px;}}
footer {{visibility: hidden;}}
/* Menú de pestañas: sin scroll horizontal, pestañas repartidas en todo el ancho */
div[data-testid="stTabs"] [role="tablist"] {{
  overflow: visible !important; flex-wrap: wrap; gap: .35rem; scrollbar-width: none;
  background: {T['panel']}; border: 1px solid {T['borde']}; border-radius: .7rem; padding: .3rem;}}
div[data-testid="stTabs"] [role="tablist"]::-webkit-scrollbar {{display: none;}}
div[data-testid="stTabs"] [role="tab"] {{
  flex: 1 1 0; display: flex; justify-content: center; padding: .5rem .75rem; margin: 0 !important;
  border-radius: .5rem; color: {T['tab']}; transition: background .15s;}}
div[data-testid="stTabs"] [role="tab"] p {{font-size: .95rem; font-weight: 600; margin: 0;}}
div[data-testid="stTabs"] [role="tab"]:hover {{background: {T['hover']};}}
div[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{background: {T['sel_bg']}; color: {T['tab_sel']};}}
div[data-testid="stTabs"] .react-aria-SelectionIndicator {{display: none;}}
div[data-testid="stTabs"] [role="tabpanel"] {{overflow: visible !important;}}
h1 {{font-size: 1.75rem !important; padding: 0 !important;}}
.subt {{color: {T['sub']}; font-size: .9rem; margin-top: -.35rem;}}
div[data-testid="stSlider"] {{padding-bottom: 0;}}
</style>
""")

COLORES = {"Random Forest": "#5B8DEF", "Árbol de Decisión": "#F5A524", "KNN": "#A78BFA"}
ICONO = {"Random Forest": ":material/forest:", "Arbol de Decision": ":material/account_tree:",
         "KNN": ":material/hub:"}
BONITO = {"Random Forest": "Random Forest", "Arbol de Decision": "Árbol de Decisión", "KNN": "KNN"}
ESCALA = alt.Scale(domain=list(COLORES), range=list(COLORES.values()))


@st.cache_resource
def cargar_modelos():
    meta = json.loads((MODELS / "metadata.json").read_text(encoding="utf-8"))
    rep = json.loads((ROOT / "outputs" / "reporte.json").read_text(encoding="utf-8"))
    archivos = {"Random Forest": "random_forest", "Arbol de Decision": "arbol_de_decision", "KNN": "knn"}
    return {k: joblib.load(MODELS / f"{v}.joblib") for k, v in archivos.items()}, meta, rep


modelos, meta, rep = cargar_modelos()
NUM, CAT = meta["features"]["num"], meta["features"]["cat"]
UMB = meta["umbrales"]
UT = meta["umbrales_target"]


@st.dialog("Cómo usar esta web", width="large")
def ayuda():
    st.markdown(f"""
Esta web estima si un **servicio educativo** (colegio de Primaria o Secundaria) tendrá **riesgo alto
de deserción o atraso escolar** en el año en curso. Usa datos abiertos del MINEDU (SIAGIE 2023→2024).
Se considera *riesgo alto* una tasa de retiro ≥ {UT['retiro']:.0%} o un atraso escolar ≥ {UT['atraso']:.0%}.

**:material/analytics: Predecir un colegio**
1. Elige el nivel y el tipo de gestión.
2. Escribe la matrícula del año anterior y la del año actual.
3. Mueve los indicadores del **año anterior**: % de atraso, retirados, desaprobados, etc.
4. Abajo se ven los tres modelos. Cada uno muestra su probabilidad y su umbral. Si la probabilidad
   supera el umbral, el colegio se marca como **riesgo alto**.

**:material/upload_file: Predicción por lote**
1. Descarga la plantilla CSV y llénala con un colegio por fila. Los porcentajes van como
   proporción: 25% se escribe 0.25. Las celdas vacías se imputan.
2. Súbela, elige el modelo y descarga el archivo con la probabilidad de cada colegio.

**:material/bar_chart: Comparativo de modelos**: métricas en el conjunto de prueba, tiempos,
matrices de confusión, variables más importantes y el efecto del escalado en KNN.

**:material/shield: Robustez**: cómo cae el rendimiento de cada modelo cuando los datos llegan
incompletos, con ruido o con errores de unidades.

**Ejemplo rápido:** Secundaria, pública de gestión directa, matrícula 60 → 48, edad 14.8,
atraso 22%, retiro 6%, desaprobados 12%, recuperación 8%. Los tres modelos deberían marcar riesgo alto.
""")
    st.caption("Random Forest es el modelo recomendado. Las predicciones son orientativas: sirven para "
               "priorizar apoyo, no para sancionar instituciones.")


# ----------------------------------------------------------------- encabezado
h1, h3, h2 = st.columns([0.66, 0.17, 0.17], vertical_alignment="center")
with h1:
    st.title(":material/school: Riesgo de deserción y atraso escolar")
    st.html('<div class="subt">Caso 5 · Datos abiertos MINEDU (SIAGIE) 2023→2024 · '
            'KNN vs. Árbol de Decisión vs. Random Forest</div>')
with h3:
    if st.button("Modo claro" if OSCURO else "Modo oscuro",
                 icon=":material/light_mode:" if OSCURO else ":material/dark_mode:", width="stretch"):
        st.html(f"""<script>localStorage.setItem({CLAVE_TEMA}, JSON.stringify('{"Light" if OSCURO else "Dark"}'));
window.location.reload();</script>""", unsafe_allow_javascript=True)
with h2:
    if st.button("Cómo usar", icon=":material/error:", width="stretch"):
        ayuda()

tab1, tab2, tab3, tab4 = st.tabs([":material/analytics: Predecir un colegio",
                                  ":material/upload_file: Predicción por lote",
                                  ":material/bar_chart: Comparativo de modelos",
                                  ":material/shield: Robustez"])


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


# ----------------------------------------------------------------- 1. individual
with tab1:
    st.caption(f"Ingresa los indicadores del **año anterior** y la matrícula actual. Riesgo alto = retiro ≥ "
               f"{UT['retiro']:.0%} o atraso ≥ {UT['atraso']:.0%} en el año en curso.")
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    with c1:
        nivel = st.selectbox("Nivel", ["Primaria", "Secundaria"])
        gestion = st.selectbox("Gestión", meta["gestion"])
        mat23 = st.number_input("Matrícula año anterior", 0, 5000, 120)
        mat24 = st.number_input("Matrícula año actual", 10, 5000, 115)
    with c2:
        edad = st.number_input("Edad promedio (años)", 0.0, 60.0, 9.0 if nivel == "Primaria" else 14.0, 0.1)
        atraso = st.slider("% con atraso escolar", 0.0, 100.0, 5.0, 0.5)
        retiro = st.slider("% retirados", 0.0, 100.0, 1.0, 0.5)
    with c3:
        desap = st.slider("% desaprobados", 0.0, 100.0, 3.0, 0.5)
        recup = st.slider("% requiere recuperación", 0.0, 100.0, 1.0, 0.5)
        mujer = st.slider("% mujeres", 0.0, 100.0, 50.0, 0.5)
    with c4:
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
        st.warning(a, icon=":material/warning:")

    cols = st.columns(3, gap="medium")
    for col, nombre in zip(cols, ["Random Forest", "Arbol de Decision", "KNN"]):
        p, yhat = predecir(df1, nombre)
        with col, st.container(border=True):
            extra = " :blue-badge[:material/star: Recomendado]" if nombre == "Random Forest" else ""
            st.markdown(f"**{ICONO[nombre]} {BONITO[nombre]}**{extra}")
            estado = (":red-badge[:material/warning: RIESGO ALTO]" if yhat[0]
                      else ":green-badge[:material/check_circle: Riesgo bajo]")
            st.markdown(f"### {estado}")
            st.progress(float(p[0]), text=f"Probabilidad **{p[0]:.1%}** · umbral {UMB[nombre]:.0%}")

# ----------------------------------------------------------------- 2. lote
with tab2:
    st.caption("Sube un CSV con un colegio por fila. Los porcentajes van como proporción (0–1) y las celdas "
               "vacías se imputan.")
    plantilla = pd.DataFrame([{k: (v if not isinstance(v, float) or not np.isnan(v) else "") for k, v in row.items()}])
    b1, b2, b3 = st.columns([1, 1, 2], vertical_alignment="bottom")
    with b1:
        modelo_lote = st.selectbox("Modelo", list(modelos), format_func=lambda m: BONITO[m], key="ml")
    with b2:
        st.download_button("Descargar plantilla", plantilla.to_csv(index=False), "plantilla.csv", "text/csv",
                           icon=":material/download:", width="stretch")
    with b3:
        with st.popover("Columnas requeridas", icon=":material/view_column:", width="stretch"):
            st.markdown("\n".join(f"- `{c}`" for c in NUM + CAT))
    f = st.file_uploader("CSV de colegios", type="csv", label_visibility="collapsed")
    if f is not None:
        dfl = pd.read_csv(f)
        faltan = [c for c in NUM + CAT if c not in dfl.columns]
        if faltan:
            st.error(f"Faltan columnas: {faltan}", icon=":material/error:")
        else:
            p, yhat = predecir(dfl, modelo_lote)
            dfl.insert(0, "riesgo_alto", np.where(yhat == 1, "Alto", "Bajo"))
            dfl.insert(1, "prob_riesgo", p.round(4))
            st.success(f"{int(yhat.sum())} de {len(dfl)} colegios clasificados con riesgo alto.",
                       icon=":material/task_alt:")
            st.dataframe(dfl.sort_values("prob_riesgo", ascending=False), width="stretch", hide_index=True,
                         column_config={"prob_riesgo": st.column_config.ProgressColumn(
                             "Probabilidad", min_value=0, max_value=1, format="percent")})
            st.download_button("Descargar resultados", dfl.to_csv(index=False), "predicciones.csv", "text/csv",
                               icon=":material/download:")


# ----------------------------------------------------------------- utilidades de graficos
def base_chart(c, h=280):
    return c.properties(height=h).configure_view(strokeWidth=0).configure_axis(
        gridColor=T["grid"], domainColor=T["dom"], labelColor=T["eje"], titleColor=T["eje"]
    ).configure_legend(labelColor=T["texto"], titleColor=T["eje"], orient="bottom")


# ----------------------------------------------------------------- 3. comparativo
with tab3:
    res = pd.DataFrame(meta["resultados"]).T
    res.index = [BONITO[i] for i in res.index]
    k1, k2, k3, k4 = st.columns(4)
    mejor = res["F1"].astype(float).idxmax()
    k1.metric("Mejor F1", f"{float(res.loc[mejor, 'F1']):.3f}", mejor, delta_color="off", delta_arrow="off", border=True, icon=":material/emoji_events:")
    k2.metric("Mejor AUC", f"{res['AUC'].astype(float).max():.3f}", res["AUC"].astype(float).idxmax(),
              delta_color="off", delta_arrow="off", border=True, icon=":material/show_chart:")
    k3.metric("Inferencia más rápida", f"{res['t_inferencia_s'].astype(float).min()*1000:.0f} ms",
              res["t_inferencia_s"].astype(float).idxmin(), delta_color="off", delta_arrow="off", border=True, icon=":material/bolt:")
    k4.metric("Prueba", f"{rep['n_test']:,} colegios", "25% del total", delta_color="off", delta_arrow="off", border=True, icon=":material/dataset:")

    g1, g2 = st.columns([3, 2], gap="medium")
    with g1, st.container(border=True):
        st.markdown("**:material/leaderboard: Métricas en el conjunto de prueba**")
        m = res[["Accuracy", "Precision", "Recall", "F1", "AUC"]].astype(float).reset_index(names="Modelo") \
            .melt("Modelo", var_name="Métrica", value_name="Valor")
        ch = alt.Chart(m).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
            x=alt.X("Métrica:N", sort=["Accuracy", "Precision", "Recall", "F1", "AUC"], title=None,
                    axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("Modelo:N", sort=list(COLORES)),
            y=alt.Y("Valor:Q", scale=alt.Scale(domain=[0, 1]), title=None),
            color=alt.Color("Modelo:N", scale=ESCALA, title=None),
            tooltip=["Modelo", "Métrica", alt.Tooltip("Valor:Q", format=".3f")])
        st.altair_chart(base_chart(ch, 300), width="stretch")
    with g2, st.container(border=True):
        st.markdown("**:material/timer: Costo computacional**")
        t = res[["t_entrenamiento_s", "t_inferencia_s"]].astype(float).rename(
            columns={"t_entrenamiento_s": "Entrenamiento", "t_inferencia_s": "Inferencia (test)"}) \
            .reset_index(names="Modelo").melt("Modelo", var_name="Fase", value_name="Segundos")
        ch = alt.Chart(t).mark_bar(cornerRadiusEnd=3).encode(
            y=alt.Y("Modelo:N", sort=list(COLORES), title=None),
            x=alt.X("Segundos:Q", title="segundos"),
            yOffset="Fase:N",
            color=alt.Color("Fase:N", scale=alt.Scale(range=["#5B8DEF", "#34D399"]), title=None),
            tooltip=["Modelo", "Fase", alt.Tooltip("Segundos:Q", format=".3f")])
        st.altair_chart(base_chart(ch, 300), width="stretch")

    with st.container(border=True):
        st.markdown("**:material/table: Cuadro comparativo de rendimiento sistémico**")
        tabla = res[["Accuracy", "Precision", "Recall", "F1", "AUC", "t_entrenamiento_s", "t_inferencia_s",
                     "umbral", "Explicabilidad"]].reset_index(names="Modelo")
        st.dataframe(tabla, hide_index=True, width="stretch", column_config={
            **{c: st.column_config.ProgressColumn(c, min_value=0, max_value=1, format="%.3f")
               for c in ["Accuracy", "Precision", "Recall", "F1", "AUC"]},
            "t_entrenamiento_s": st.column_config.NumberColumn("Entrenamiento (s)", format="%.3f"),
            "t_inferencia_s": st.column_config.NumberColumn("Inferencia (s)", format="%.3f"),
            "umbral": st.column_config.NumberColumn("Umbral", format="%.2f", width="small"),
            "Explicabilidad": st.column_config.TextColumn("Explicabilidad", width="small")})

    with st.container(border=True):
        st.markdown("**:material/grid_view: Matrices de confusión** (filas = real, columnas = predicho)")
        cc = st.columns(3)
        for col, (nombre, mat) in zip(cc, rep["matrices_confusion"].items()):
            d = pd.DataFrame([{"Real": r, "Predicho": c, "n": mat[i][j],
                               "pct": mat[i][j] / sum(mat[i])}
                              for i, r in enumerate(["Bajo", "Alto"]) for j, c in enumerate(["Bajo", "Alto"])])
            base = alt.Chart(d).encode(x=alt.X("Predicho:N", sort=["Bajo", "Alto"], axis=alt.Axis(labelAngle=0)),
                                       y=alt.Y("Real:N", sort=["Bajo", "Alto"]))
            heat = base.mark_rect(cornerRadius=4).encode(
                color=alt.Color("pct:Q", scale=alt.Scale(range=[T["celda"], COLORES[BONITO[nombre]]], domain=[0, 1]),
                                legend=None), tooltip=["Real", "Predicho", "n", alt.Tooltip("pct:Q", format=".1%")])
            txt = base.mark_text(fontSize=15, fontWeight="bold").encode(
                text=alt.Text("n:Q", format=","),
                color=alt.condition("datum.pct > 0.5", alt.value("#FFFFFF"), alt.value(T["texto"])))
            with col:
                st.markdown(f"{ICONO[nombre]} **{BONITO[nombre]}**")
                st.altair_chart(base_chart(heat + txt, 190), width="stretch")

    g3, g4 = st.columns(2, gap="medium")
    with g3, st.container(border=True):
        st.markdown("**:material/insights: Variables más importantes (Random Forest)**")
        imp = pd.Series(rep["importancias_rf"]).head(10).reset_index()
        imp.columns = ["Variable", "Importancia"]
        ch = alt.Chart(imp).mark_bar(cornerRadiusEnd=3, color="#5B8DEF").encode(
            y=alt.Y("Variable:N", sort="-x", title=None), x=alt.X("Importancia:Q", title=None),
            tooltip=["Variable", alt.Tooltip("Importancia:Q", format=".3f")])
        st.altair_chart(base_chart(ch, 320), width="stretch")
    with g4, st.container(border=True):
        st.markdown("**:material/straighten: Giro de ingeniería: escalado en KNN**")
        gi = pd.DataFrame(meta["giro"]).T.reset_index(names="Escalado")
        gi["tipo"] = np.where(gi["Escalado"] == "Sin escalado", "Sin escalar", "Escalado")
        ch = alt.Chart(gi).mark_bar(cornerRadiusEnd=3).encode(
            y=alt.Y("Escalado:N", sort=list(gi["Escalado"]), title=None),
            x=alt.X("F1:Q", scale=alt.Scale(domain=[0, 0.8]), title="F1 de KNN"),
            color=alt.Color("tipo:N", scale=alt.Scale(domain=["Sin escalar", "Escalado"],
                                                      range=["#F87171", "#A78BFA"]), legend=None),
            tooltip=["Escalado", alt.Tooltip("F1:Q", format=".3f"), alt.Tooltip("AUC:Q", format=".3f")])
        lbl = ch.mark_text(align="left", dx=4, color=T["texto"]).encode(text=alt.Text("F1:Q", format=".3f"))
        st.altair_chart(base_chart(ch + lbl, 250), width="stretch")
        st.caption("Sin escalar, las dos variables de matrícula aportan casi toda la distancia euclidiana "
                   "y KNN ignora los indicadores de trayectoria.")

# ----------------------------------------------------------------- 4. robustez
with tab4:
    st.caption(f"Simulación de fallas en producción sobre la variable principal **{meta['variable_principal']}**.")
    r1, r2 = st.columns([1, 1], gap="medium")
    with r1, st.container(border=True):
        st.markdown("**:material/trending_down: Curva de degradación (datos faltantes)**")
        cu = pd.DataFrame(rep["curva_degradacion"]).T
        cu.index = cu.index.astype(float)
        cu = cu.rename(columns=BONITO).reset_index(names="Fracción").melt("Fracción", var_name="Modelo",
                                                                          value_name="F1")
        ch = alt.Chart(cu).mark_line(point=True, strokeWidth=2.5).encode(
            x=alt.X("Fracción:Q", axis=alt.Axis(format="%"), title="registros sin el dato"),
            y=alt.Y("F1:Q", scale=alt.Scale(domain=[0.35, 0.75]), title="F1"),
            color=alt.Color("Modelo:N", scale=ESCALA, title=None),
            tooltip=["Modelo", alt.Tooltip("Fracción:Q", format=".0%"), alt.Tooltip("F1:Q", format=".3f")])
        regla = alt.Chart(pd.DataFrame({"x": [0.3]})).mark_rule(strokeDash=[4, 4], color=T["sub"]).encode(x="x:Q")
        st.altair_chart(base_chart(ch + regla, 330), width="stretch")
    with r2, st.container(border=True):
        st.markdown("**:material/grid_on: F1 por escenario de falla**")
        pert = meta["perturbacion"]
        CORTO = {"Random Forest": "R. Forest", "Arbol de Decision": "Árbol", "KNN": "KNN"}
        hm = pd.DataFrame([{"Escenario": e, "Modelo": CORTO[mo], "F1": v["F1"]}
                           for e, r in pert.items() for mo, v in r.items()])
        base = alt.Chart(hm).encode(x=alt.X("Modelo:N", sort=list(CORTO.values()), title=None,
                                            axis=alt.Axis(labelAngle=0, orient="top", labelOverlap=False, labelFontWeight="bold")),
                                    y=alt.Y("Escenario:N", sort=list(pert), title=None,
                                            axis=alt.Axis(labelLimit=260)))
        heat = base.mark_rect(cornerRadius=4).encode(
            color=alt.Color("F1:Q", scale=alt.Scale(scheme="redyellowgreen", domain=[0.3, 0.75]), legend=None),
            tooltip=["Escenario", "Modelo", alt.Tooltip("F1:Q", format=".3f")])
        txt = base.mark_text(fontWeight="bold", color="#0B1120").encode(text=alt.Text("F1:Q", format=".3f"))
        st.altair_chart(base_chart(heat + txt, 330), width="stretch")
    st.info("**Prueba tú mismo:** en *Predecir un colegio* pon una edad de 35 años o un atraso de 100% y "
            "observa cómo cambian (o no) las predicciones de cada modelo.", icon=":material/science:")

st.caption("Proyecto académico. Las predicciones son orientativas para priorizar intervenciones; "
           "no deben usarse para sancionar ni estigmatizar a instituciones educativas.")
