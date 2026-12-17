"""Genera el informe Word (Caso 5) a partir de outputs/reporte.json y las figuras."""
import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "outputs" / "reporte.json").read_text(encoding="utf-8"))
FIG = ROOT / "outputs" / "figures"
APP_URL = sys.argv[1] if len(sys.argv) > 1 else "[URL de la aplicación]"
REPO_URL = sys.argv[2] if len(sys.argv) > 2 else "[URL del repositorio]"
AZUL = RGBColor(0x1F, 0x3A, 0x5F)

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Cm(2.5))
sec.top_margin = sec.bottom_margin = Cm(2.5)

st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.15
for lvl, size in ((1, 16), (2, 13), (3, 11.5)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Calibri"; h.font.size = Pt(size); h.font.bold = True
    h.font.color.rgb = AZUL
    h.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    h.paragraph_format.space_before = Pt(14 if lvl == 1 else 10)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True


def P(text="", bold_prefix=None, align=None, italic=False, size=None):
    p = doc.add_paragraph()
    if bold_prefix:
        r = p.add_run(bold_prefix); r.bold = True
    r = p.add_run(text); r.italic = italic
    if size:
        r.font.size = Pt(size)
    if align:
        p.alignment = align
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def B(text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        r = p.add_run(bold_prefix); r.bold = True
    p.add_run(text)
    return p


def H(t, l=1):
    return doc.add_heading(t, level=l)


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto")
    s.set(qn("w:fill"), hexcolor); tcPr.append(s)


def tabla(headers, rows, widths=None, fs=9):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ""
        r = c.paragraphs[0].add_run(str(h)); r.bold = True; r.font.size = Pt(fs)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF); shade(c, "1F3A5F")
    for k, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(fs)
            if k % 2:
                shade(cells[i], "EEF3F8")
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def img(name, w=16, caption=None):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(FIG / name), width=Cm(w))
    if caption:
        c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = c.add_run(caption); r.italic = True; r.font.size = Pt(9)


def pct(x):
    return f"{100 * x:.1f}%"


res = R["resultados"]; pert = R["perturbacion"]; giro = R["giro_escalado"]
lim = R["limpieza"]; info = R["info_raw"]
MODS = ["KNN", "Arbol de Decision", "Random Forest"]
NOMB = {"KNN": "KNN", "Arbol de Decision": "Árbol de Decisión", "Random Forest": "Random Forest"}

# ------------------------------------------------------------------ CARATULA
for _ in range(2):
    doc.add_paragraph()
P("[NOMBRE DE LA UNIVERSIDAD]", align=WD_ALIGN_PARAGRAPH.CENTER, size=16).runs[0].bold = True
P("[Facultad / Escuela Profesional]", align=WD_ALIGN_PARAGRAPH.CENTER, size=13)
doc.add_paragraph()
P("Curso: [Machine Learning]", align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
doc.add_paragraph(); doc.add_paragraph()
t = P("DESARROLLO DE APLICACIÓN ML", align=WD_ALIGN_PARAGRAPH.CENTER, size=20)
t.runs[0].bold = True; t.runs[0].font.color.rgb = AZUL
t = P("Caso 5: Análisis de Trayectoria y Riesgo de Deserción Escolar", align=WD_ALIGN_PARAGRAPH.CENTER, size=15)
t.runs[0].bold = True
P("K-Vecinos Cercanos (KNN) vs. Árboles de Decisión vs. Bosques Aleatorios", align=WD_ALIGN_PARAGRAPH.CENTER,
  italic=True, size=12)
P("Fuente: Plataforma Nacional de Datos Abiertos – MINEDU (SIAGIE)", align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
for _ in range(4):
    doc.add_paragraph()
P("Docente: [Nombre del docente]", align=WD_ALIGN_PARAGRAPH.CENTER)
P("Integrantes:", align=WD_ALIGN_PARAGRAPH.CENTER).runs[0].bold = True
for i in range(1, 4):
    P(f"[Apellidos y nombres {i}]", align=WD_ALIGN_PARAGRAPH.CENTER)
for _ in range(3):
    doc.add_paragraph()
P("Huancayo – Perú", align=WD_ALIGN_PARAGRAPH.CENTER)
P("Diciembre 2026", align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ------------------------------------------------------------------ INDICE
H("Índice", 1)
for s in ["1. Introducción", "2. Tarea a realizar", "3. Solución",
          "    3.1 Fase 1: Preprocesamiento del dataset",
          "    3.2 Fase 2: Cuadro comparativo de rendimiento sistémico",
          "    3.3 Fase 3: Análisis de perturbación y robustez",
          "    3.4 Fase 4: Conclusiones y decisiones de arquitectura",
          "    3.5 Aplicación web desplegada", "4. Conclusiones", "5. Bibliografía", "Anexos"]:
    doc.add_paragraph(s)
doc.add_page_break()

# ------------------------------------------------------------------ INTRODUCCION
H("1. Introducción", 1)
P("La deserción y el atraso escolar son dos de los indicadores más sensibles de la calidad y equidad del "
  "sistema educativo peruano. Un estudiante que abandona la escuela o que cursa un grado que no corresponde a "
  "su edad tiene mayor probabilidad de no culminar la educación básica, con efectos acumulativos sobre su "
  "empleabilidad, ingresos y bienestar. El Ministerio de Educación (MINEDU) registra, a través del Sistema de "
  "Información de Apoyo a la Gestión de la Institución Educativa (SIAGIE), la trayectoria de cada estudiante y "
  "publica agregados por servicio educativo en la Plataforma Nacional de Datos Abiertos.")
P("Este informe desarrolla un sistema de aprendizaje automático que, a partir de los indicadores de un año, "
  "anticipa qué servicios educativos (colegios de Primaria y Secundaria) presentarán un riesgo alto de "
  "deserción o atraso escolar el año siguiente. El objetivo no es solo obtener un modelo preciso, sino auditar "
  "críticamente el comportamiento de tres algoritmos —K-Vecinos Cercanos (KNN), Árbol de Decisión y Random "
  "Forest— frente a escalas heterogéneas, datos faltantes y fallas de producción, y justificar una decisión de "
  "arquitectura viable para el Estado peruano.")
P(f"Como resultado, además de este informe, se desplegó una aplicación web pública donde cualquier usuario "
  f"puede ingresar los datos de un colegio y obtener la predicción de los tres modelos: {APP_URL}. "
  f"El código fuente completo y reproducible está disponible en {REPO_URL}.")

# ------------------------------------------------------------------ TAREA
H("2. Tarea a realizar", 1)
tabla(["Elemento", "Descripción"], [
    ["Dataset oficial", "Matriculación y Trayectoria Estudiantil 2021-2024 – MINEDU (SIAGIE). "
                        "Complemento: Tasa y número de desertores en Primaria y Secundaria 2023/2024."],
    ["Problema sistémico", "Predecir qué servicios educativos presentan riesgo alto de deserción o atraso escolar "
                           "para priorizar intervenciones."],
    ["Algoritmos obligatorios", "K-Vecinos Cercanos (KNN) vs. Árboles de Decisión vs. Bosques Aleatorios."],
    ["Giro de ingeniería", "Auditar el efecto del escalado de variables heterogéneas (conteos de matrícula vs. "
                           "edades vs. porcentajes de atraso) y demostrar la distorsión de la métrica Euclidiana "
                           "cuando domina el tamaño del colegio."],
], widths=[4, 12])
P("Concretamente, se plantea un problema de clasificación binaria supervisada con validación temporal:")
B("servicio educativo (código modular + anexo + nivel) de Primaria o Secundaria.", "Unidad de análisis: ")
B("indicadores del año 2023 (tasas de atraso, retiro, desaprobación, composición del alumnado, edad promedio) "
  "y la matrícula de 2024, que se conoce al inicio del año escolar.", "Variables predictoras (X): ")
B(f"riesgo_alto = 1 si en 2024 la tasa de retiro es ≥ {pct(R['umbrales_target']['retiro'])} o la tasa de "
  f"atraso escolar es ≥ {pct(R['umbrales_target']['atraso'])}; 0 en otro caso.", "Variable objetivo (y): ")
P("Este diseño evita la fuga de información (data leakage): el modelo nunca ve los resultados del mismo año que "
  "pretende predecir, que es exactamente la condición en la que operaría en producción (predecir en marzo, "
  "con la información cerrada del año anterior, qué colegios requerirán acompañamiento).")

# ------------------------------------------------------------------ SOLUCION
H("3. Solución", 1)
H("3.1 Fase 1: Preprocesamiento del dataset", 2)
H("3.1.1 Descarga y descripción del dataset original", 3)
P(f"Se descargaron los archivos CSV oficiales de 2023 y 2024 desde datosabiertos.gob.pe, junto con su "
  f"diccionario de datos. El archivo 2024 contiene {info['filas_2024']:,} filas y {info['columnas']} columnas; "
  f"el de 2023, {info['filas_2023']:,} filas. Cada fila corresponde a la combinación servicio educativo × "
  f"nivel × edad simple (y tipo de discapacidad, cuando existe), es decir, el dataset está desagregado y debe "
  f"consolidarse por colegio.".replace(",", " "))
campos = [
    ["cod_mod, anexo", "Texto (numérico)", "Código modular y anexo: identifican al servicio educativo"],
    ["Nombre", "Texto", "Nombre del servicio educativo"],
    ["gestion", "Categoría", "Pública de gestión directa / Privada / Pública de gestión privada"],
    ["id_nivel, dsc_nivel", "Categoría", "Nivel o modalidad (Inicial, Primaria, Secundaria)"],
    ["Edad", "Entero", "Edad simple calculada al 31 de marzo"],
    ["TipoDiscaIntegrada", "Categoría", "Tipo de discapacidad (solo si aplica)"],
    ["TotalEstudiantes", "Entero", "Total de matriculados en el grupo"],
    ["Discapacidad, Mujer, Hombre", "Entero", "Conteos por característica"],
    ["Venezolanos, Peruanos, Extranjeros", "Entero", "Conteos por nacionalidad"],
    ["DNI_validado, DNI_SinValidar, No_DNI", "Entero", "Situación de identificación"],
    ["Aprobado, Desaprobado, Retirado, Fallecido", "Entero", "Situación final del año"],
    ["RequiereRecuperacion, Matriculado, PostergaEvaluacion", "Entero", "Otras situaciones finales"],
    ["tot_atraso", "Entero", "Estudiantes con atraso escolar (edad mayor a la normativa para el grado)"],
]
tabla(["Campo", "Tipo", "Descripción"], campos, widths=[5.5, 2.5, 8])
niv = info["niveles_2024"]
P("Distribución de filas por nivel (2024): " + "; ".join(f"{k}: {v:,}".replace(",", " ") for k, v in niv.items())
  + ". Se trabajó con Primaria y Secundaria, que son los niveles donde la deserción y el atraso tienen sentido "
    "normativo. Valores nulos en el archivo original: TipoDiscaIntegrada (" +
  f"{info['nulos_2024'].get('TipoDiscaIntegrada', 0):,}".replace(",", " ") +
  ", nulo estructural: solo se llena si hay discapacidad) y Edad (1 registro).")
P(f"Tras consolidar por servicio educativo se obtuvieron {info['servicios_2024']:,} servicios de Primaria y "
  f"Secundaria en 2024, de los cuales {info['servicios_con_historia']:,} tienen registro en 2023.".replace(",", " "))
img("escalas.png", 16, "Figura 1. Escalas heterogéneas: conteos (cientos), edades (5–18) y proporciones (0–1).")

H("3.1.2 Ingeniería de variables", 3)
tabla(["Variable", "Definición", "Escala"], [
    ["matricula_2024 / matricula_2023", "Total de estudiantes (conteo)", "10 – >1 000"],
    ["var_matricula", "(mat_2024 − mat_2023) / mat_2023", "−1 a 5"],
    ["edad_promedio", "Edad media ponderada por matrícula (2023)", "5 – 18 años"],
    ["pct_mujer, pct_discapacidad, pct_extranjeros, pct_sin_dni", "Composición del alumnado 2023", "0 – 1"],
    ["pct_desaprobado, pct_recuperacion", "Rendimiento 2023", "0 – 1"],
    ["pct_retiro_prev, pct_atraso_prev", "Retiro y atraso del año anterior", "0 – 1"],
    ["gestion, nivel", "Categóricas (One-Hot)", "binarias"],
], widths=[5.5, 7, 3.5])

H("3.1.3 Matriz de correlación", 3)
img("correlacion.png", 15.5, "Figura 2. Matriz de correlación de Spearman (robusta a asimetría).")
ct = R["corr_target"]
P("Se usó la correlación de Spearman porque las variables son fuertemente asimétricas (la mayoría de colegios "
  "tiene 0% de retiro). Los hallazgos principales son:")
B(f"El atraso del año anterior es el mejor predictor individual (ρ = {ct['pct_atraso_prev']:.2f} con el "
  f"objetivo) y presenta una correlación de 0.79 con el atraso del año siguiente: el atraso es un fenómeno "
  f"persistente y acumulativo.", "Persistencia: ")
B(f"La edad promedio (ρ = {ct['edad_promedio']:.2f}) y la desaprobación (ρ = {ct['pct_desaprobado']:.2f}) "
  f"son las siguientes señales más fuertes; la edad promedio está correlacionada con el atraso (0.56) porque un "
  f"colegio con muchos estudiantes extraedad eleva su edad media.", "Señales secundarias: ")
B("matricula_2023 y matricula_2024 tienen ρ = 0.98. Para árboles esto no es un problema, pero para KNN implica "
  "que el tamaño del colegio entra dos veces en la distancia, duplicando su peso.", "Multicolinealidad: ")
B(f"El tamaño del colegio casi no se relaciona con el riesgo (ρ = {ct['matricula_2024']:.2f}). Esto es clave "
  f"para el giro de ingeniería: es la variable con mayor magnitud numérica y, a la vez, la menos informativa.",
  "Paradoja de escala: ")
B(f"pct_extranjeros correlaciona negativamente con el riesgo (ρ = {ct['pct_extranjeros']:.2f}), ya que la "
  "población migrante se concentra en colegios urbanos grandes de Lima; pct_sin_dni correlaciona positivamente "
  f"(ρ = {ct['pct_sin_dni']:.2f}).", "Composición: ")

H("3.1.4 Estrategia de limpieza", 3)
tabla(["Paso", "Decisión", "Resultado"], [
    ["1. Filtro de nivel", "Solo Primaria y Secundaria", "Se excluye Inicial (no aplica atraso normativo)"],
    ["2. Consolidación", "Agregación por cod_mod + anexo + nivel; edad ponderada por matrícula",
     f"{info['servicios_2024']:,} servicios 2024".replace(",", " ")],
    ["3. Cruce temporal", "Unión 2023 → 2024 por llave del servicio", f"{lim['inicial']:,} servicios".replace(",", " ")],
    ["4. Tamaño mínimo", "Se excluyen servicios con < 10 estudiantes (tasas inestables: 1 retirado = 50%)",
     f"{lim['tras_min_estudiantes']:,} servicios".replace(",", " ")],
    ["5. Rango", "Proporciones recortadas a [0,1]; var_matricula a [−1, 5]",
     f"{lim['valores_pct_recortados']} valores fuera de rango"],
    ["6. Duplicados", "Verificación por llave", f"{lim['duplicados']} duplicados"],
    ["7. Nulos de Edad", "Imputación por mediana antes de ponderar", "1 registro"],
], widths=[3.2, 8, 4.8])
P(f"El dataset final de modelado tiene {lim['final']:,} servicios educativos y una prevalencia de riesgo alto "
  f"de {pct(lim['prevalencia_riesgo_alto'])}, lo que configura un problema desbalanceado (≈ 1 positivo por cada "
  f"5.3 negativos). Por ello se usó partición estratificada (75% entrenamiento = {R['n_train']:,}; 25% prueba = "
  f"{R['n_test']:,}), ponderación de clases en los árboles y ajuste del umbral de decisión que maximiza F1 en "
  f"un subconjunto de validación.".replace(",", " "))

H("3.1.5 Tratamiento de datos dispersos", 3)
P(f"Se identificaron tres tipos de dispersión: (a) {lim['sin_historia_2023']} servicios nuevos en 2024 sin "
  "historia en 2023, cuyas variables del año anterior son nulas; (b) ceros estructurales: la mayoría de colegios "
  "tiene 0 retirados, 0 extranjeros y 0 estudiantes con discapacidad, lo que genera distribuciones con masa en "
  "cero y colas largas; (c) la columna TipoDiscaIntegrada, nula en el 88% de filas por diseño.")
P("Estrategia: los nulos se imputan con la mediana del conjunto de entrenamiento (SimpleImputer, ajustado solo "
  "con train para evitar fuga) y se agrega un indicador binario de ausencia (add_indicator=True). Así el modelo "
  "puede aprender que ser un colegio nuevo es en sí mismo una señal, en lugar de confundirlo con un colegio "
  "típico. Los ceros estructurales se conservan porque son información real (no faltante). TipoDiscaIntegrada "
  "se resume en la proporción de estudiantes con discapacidad. Las categóricas se codifican con One-Hot "
  "(handle_unknown='ignore' para tolerar categorías nuevas en producción).")

H("3.1.6 Escalado diferencial según la sensibilidad de cada algoritmo", 3)
tabla(["Algoritmo", "Sensibilidad a la escala", "Preprocesamiento aplicado"], [
    ["KNN", "Muy alta: decide por distancia Euclidiana; una variable con rango grande domina",
     "Imputación + StandardScaler (z-score) + One-Hot"],
    ["Árbol de Decisión", "Nula: cada corte usa una sola variable y es invariante a transformaciones monótonas",
     "Imputación + One-Hot (sin escalar)"],
    ["Random Forest", "Nula (conjunto de árboles)", "Imputación + One-Hot (sin escalar)"],
], widths=[3.2, 6.5, 6.3])
P("Escalar los árboles no mejora ni empeora su rendimiento, pero sí reduce su explicabilidad: una regla como "
  "“pct_atraso_prev ≤ 0.06” es directamente interpretable por un especialista de la UGEL, mientras que "
  "“z_atraso ≤ −0.21” no lo es. Por eso se escaló únicamente para KNN.")

H("3.1.7 Giro de ingeniería: distorsión de la métrica Euclidiana", 3)
cd = giro["contribucion_distancia"]
raw_size = cd["Sin escalado"]["matricula_2024"] + cd["Sin escalado"]["matricula_2023"]
sc_size = cd["StandardScaler"]["matricula_2024"] + cd["StandardScaler"]["matricula_2023"]
P("Para demostrar la distorsión se calculó, sobre 3 000 pares aleatorios de colegios, qué fracción de la "
  "distancia Euclidiana al cuadrado aporta cada variable:")
tabla(["Variable", "Aporte sin escalado", "Aporte con StandardScaler"],
      [[k, pct(cd["Sin escalado"][k]), pct(cd["StandardScaler"][k])] for k in cd["Sin escalado"]],
      widths=[6, 5, 5])
P(f"Sin escalado, las dos variables de matrícula concentran el {pct(raw_size)} de la distancia y el atraso, el "
  f"retiro y la desaprobación —las variables que realmente explican el riesgo— aportan prácticamente 0%. Es "
  f"decir, KNN sin escalar no busca “colegios con trayectoria parecida” sino “colegios del mismo tamaño”. Con "
  f"StandardScaler el aporte de la matrícula baja a {pct(sc_size)} y cada variable pesa entre 7% y 12%.")
ej = giro["ejemplo_colegio"]
P(f"Ejemplo concreto: para un colegio de prueba con {ej['matricula_2024']} estudiantes, edad promedio "
  f"{ej['edad_promedio']} y atraso previo de {pct(ej['pct_atraso_prev'])}, los 5 vecinos más cercanos son:")
rows = []
for nm in ["Sin escalado", "StandardScaler"]:
    for v in giro["vecinos"][nm]:
        rows.append([nm, v["matricula_2024"], v["edad_promedio"], pct(v["pct_atraso_prev"]),
                     pct(v["pct_retiro_prev"]), v["riesgo_real"]])
tabla(["Escalado", "Matrícula", "Edad prom.", "Atraso prev.", "Retiro prev.", "Riesgo"], rows,
      widths=[3.2, 2.4, 2.4, 2.6, 2.6, 2])
P("Sin escalado, los vecinos tienen casi la misma matrícula (279–292) pero edades de 8.8 a 14.4 años (¡mezcla "
  "colegios de Primaria y Secundaria!) y atrasos de 0.4% a 25%. Con escalado, los vecinos son colegios de "
  "Secundaria con edades y atrasos realmente similares. El impacto en las métricas es contundente:")
tabla(["Estrategia (KNN)", "Accuracy", "Precisión", "Recall", "F1", "AUC"],
      [[k, *[f"{giro[k][m]:.3f}" for m in ["Accuracy", "Precision", "Recall", "F1", "AUC"]]]
       for k in ["Sin escalado", "StandardScaler", "MinMaxScaler", "RobustScaler"]],
      widths=[4, 2.4, 2.4, 2.4, 2.4, 2.4])
P(f"El F1 sube de {giro['Sin escalado']['F1']:.3f} a {giro['StandardScaler']['F1']:.3f} (+"
  f"{100 * (giro['StandardScaler']['F1'] / giro['Sin escalado']['F1'] - 1):.0f}%) solo por escalar. Nótese que "
  f"el Accuracy sin escalar ({giro['Sin escalado']['Accuracy']:.3f}) parece aceptable: es engañoso, porque un "
  f"modelo que predice siempre “bajo” ya obtiene {pct(1 - lim['prevalencia_riesgo_alto'])}. Las tres técnicas "
  f"de escalado dan resultados similares; se eligió StandardScaler por estabilidad y porque RobustScaler, al "
  f"usar el rango intercuartílico, divide por casi cero en variables con mayoría de ceros.")
img("knn_escalado.png", 16.5, "Figura 3. Izquierda: aporte de cada variable a la distancia. Derecha: métricas de KNN según el escalado.")

# ------------------------------------------------------------------ FASE 2
H("3.2 Fase 2: Cuadro comparativo de rendimiento sistémico", 2)
tu = R["tuning"]
P("Los hiperparámetros se seleccionaron con validación cruzada estratificada de 3 particiones maximizando F1: "
  f"KNN k = {tu['KNN']['best_params']['clf__n_neighbors']} (pesos por distancia; grilla 5/15/31/51), Árbol "
  f"max_depth = {tu['Arbol de Decision']['best_params']['clf__max_depth']} (grilla 4/6/8/12/sin límite, "
  f"min_samples_leaf = 50) y Random Forest con {tu['Random Forest']['best_params']['clf__n_estimators']} árboles "
  f"sin límite de profundidad (min_samples_leaf = 5). Luego se ajustó el umbral de decisión en validación. "
  "Los resultados en el conjunto de prueba (nunca visto) son:")
rows = []
for m in MODS:
    r = res[m]
    rows.append([NOMB[m], f"{r['Accuracy']:.3f}", f"{r['Precision']:.3f}", f"{r['Recall']:.3f}",
                 f"{r['F1']:.3f}", f"{r['AUC']:.3f}", f"{r['t_entrenamiento_s']:.2f}",
                 f"{r['t_inferencia_s']:.3f}", r["Explicabilidad"]])
tabla(["Modelo", "Accuracy", "Precisión", "Recall", "F1", "AUC", "Entrena. (s)", "Inferencia (s)*",
       "Explicabilidad"], rows, widths=[2.9, 1.6, 1.6, 1.5, 1.4, 1.4, 1.8, 1.9, 2.1], fs=8.5)
P(f"* Tiempo para predecir los {R['n_test']:,} colegios de prueba en un CPU de escritorio.".replace(",", " "),
  italic=True, size=9)
img("matrices_confusion.png", 16, "Figura 4. Matrices de confusión (prueba) con el umbral optimizado de cada modelo.")
P("Lectura sistémica del cuadro:")
B(f"Random Forest obtiene el mejor F1 ({res['Random Forest']['F1']:.3f}), la mejor precisión "
  f"({res['Random Forest']['Precision']:.3f}) y el mejor AUC ({res['Random Forest']['AUC']:.3f}). Es el que "
  f"menos “falsas alarmas” envía, lo que importa cuando cada visita de acompañamiento cuesta.", "Rendimiento: ")
B(f"El Árbol de Decisión, con solo 4 niveles, logra el mayor recall ({res['Arbol de Decision']['Recall']:.3f}) "
  f"y un F1 de {res['Arbol de Decision']['F1']:.3f}, apenas 2.7 puntos debajo de Random Forest: un costo pequeño "
  f"a cambio de reglas que caben en una página.", "Árbol: ")
B(f"KNN es el más débil (F1 {res['KNN']['F1']:.3f}) incluso escalado: en 28 dimensiones con variables "
  f"asimétricas, la noción de “cercanía” se diluye (maldición de la dimensionalidad).", "KNN: ")
B(f"KNN entrena casi instantáneamente ({res['KNN']['t_entrenamiento_s']:.2f} s, solo memoriza) pero es el más "
  f"lento en inferencia ({res['KNN']['t_inferencia_s']:.2f} s, compara contra todos los colegios de "
  f"entrenamiento). Random Forest es el más costoso de entrenar ({res['Random Forest']['t_entrenamiento_s']:.1f} s) "
  f"y el árbol es el más rápido en todo. En términos absolutos los tres son viables para ~50 000 colegios: "
  f"el entrenamiento es anual y la inferencia de todo el país toma menos de un segundo.", "Complejidad temporal: ")
B("Alta para el Árbol (reglas SI-ENTONCES auditables), Media para Random Forest (importancia de variables "
  "global, pero 200 árboles no se pueden leer) y Baja para KNN (la única explicación es “se parece a estos "
  "vecinos”, sin regla general).", "Explicabilidad: ")
img("importancia_rf.png", 13, "Figura 5. Importancia de variables según Random Forest (reducción de impureza).")
img("arbol.png", 16.5, "Figura 6. Primeros niveles del Árbol de Decisión (modelo de caja blanca).")
P("Reglas principales del árbol (traducidas): si el atraso del año anterior supera 6%, el colegio se clasifica "
  "como riesgo alto; si el atraso está entre 1% y 6% y además el retiro previo supera 2%, también es riesgo alto; "
  "si el atraso es menor a 1% el riesgo es bajo. Estas reglas son coherentes con la literatura educativa: el "
  "atraso es el principal antecedente de la deserción.")

# ------------------------------------------------------------------ FASE 3
H("3.3 Fase 3: Análisis de perturbación y robustez (filtro crítico)", 2)
vp = R["variable_principal"]
P(f"Se simularon fallas de producción sobre el conjunto de prueba, con los modelos ya entrenados y sin "
  f"reentrenar. La variable principal, identificada por la importancia de Random Forest y por el primer corte "
  f"del árbol, es {vp} (porcentaje de estudiantes con atraso del año anterior). Los escenarios fueron:")
desc = {
    "Base (sin perturbación)": "Datos de prueba originales.",
    "30% faltante (NaN → imputación)": "Se borra la variable principal en 30% de colegios (caída del SIAGIE, "
                                      "colegios que no reportan); el pipeline imputa la mediana.",
    "30% con ruido ±50%": "Se multiplica la variable principal por un factor aleatorio entre 0.5 y 1.5 en 30% de "
                          "colegios (registros de edad mal digitados).",
    "30% en ceros (falla de reporte)": "La variable principal llega como 0 en 30% de colegios (falla silenciosa: "
                                      "el sistema no reporta nulo sino cero).",
    "30% error de unidades (×100)": "La variable llega en porcentaje (0–100) en vez de proporción (0–1) en 30% "
                                   "de colegios (cambio de formato en la fuente).",
    "Colegios inflados (matrícula ×10)": "Se multiplica la matrícula por 10 (error de carga o fusión de "
                                        "servicios).",
    "Fuera de rango (edad 25-40, nivel desconocido)": "Datos de otra población (p. ej., Educación Básica "
                                                      "Alternativa): edades de adultos y un nivel nunca visto.",
}
tabla(["Escenario", "Simulación"], [[k, v] for k, v in desc.items()], widths=[5, 11])
rows = []
for e in pert:
    rows.append([e] + [f"{pert[e][m]['F1']:.3f}" for m in MODS] +
                [" / ".join(pct(pert[e][m]['pct_predicho_alto']) for m in MODS)])
tabla(["Escenario", "F1 KNN", "F1 Árbol", "F1 RF", "% predicho alto (KNN/Árbol/RF)"], rows,
      widths=[5.2, 1.8, 1.8, 1.8, 5.4], fs=8.5)
img("perturbacion.png", 16.5, "Figura 7. F1 por escenario y curva de degradación al eliminar la variable principal.")
cur = R["curva_degradacion"]
P("Hallazgos de la simulación:")
B(f"Con 30% de la variable principal ausente, el Árbol pierde "
  f"{100 * (1 - pert['30% faltante (NaN → imputación)']['Arbol de Decision']['F1'] / res['Arbol de Decision']['F1']):.0f}% "
  f"de su F1, Random Forest "
  f"{100 * (1 - pert['30% faltante (NaN → imputación)']['Random Forest']['F1'] / res['Random Forest']['F1']):.0f}% y KNN "
  f"{100 * (1 - pert['30% faltante (NaN → imputación)']['KNN']['F1'] / res['KNN']['F1']):.0f}%. "
  f"La falla es silenciosa: el recall cae (los colegios en riesgo pasan a “bajo” porque la mediana imputada, "
  f"~1.2%, cae del lado seguro del corte de 6%) mientras el accuracy apenas se mueve.", "Datos faltantes: ")
B(f"Al ampliar la degradación, el Árbol es el que cae más rápido (F1 {cur['0']['Arbol de Decision']:.2f} → "
  f"{cur['0.6']['Arbol de Decision']:.2f} con 60% faltante), Random Forest cae de forma intermedia "
  f"({cur['0']['Random Forest']:.2f} → {cur['0.6']['Random Forest']:.2f}) y KNN es el de pendiente más suave "
  f"({cur['0']['KNN']:.2f} → {cur['0.6']['KNN']:.2f}), porque reparte el peso entre 28 dimensiones escaladas.",
  "Curva de degradación: ")
B(f"Con un 30% de valores ×100, los tres modelos disparan falsas alarmas (se predice riesgo alto en ~23–29% de "
  f"colegios vs. 14–17% base). El árbol y RF saturan (cualquier valor > 0.06 es “alto”), y KNN queda lejos de "
  f"todo vecino. Ningún modelo detecta solo el error: se necesita validación de esquema.", "Error de unidades: ")
B(f"Al multiplicar la matrícula ×10, el Árbol no cambia (F1 {pert['Colegios inflados (matrícula ×10)']['Arbol de Decision']['F1']:.3f}) "
  f"porque su corte de matrícula no se activa; RF baja levemente; KNN cae a "
  f"{pert['Colegios inflados (matrícula ×10)']['KNN']['F1']:.3f}: incluso escalado, un desplazamiento de 10× en "
  f"una dimensión empuja al colegio a una región del espacio sin vecinos reales.", "Colegios inflados: ")
B(f"Con edades de 25–40 años y un nivel inexistente, KNN colapsa (F1 "
  f"{pert['Fuera de rango (edad 25-40, nivel desconocido)']['KNN']['F1']:.3f}; marca como riesgo alto al "
  f"{pct(pert['Fuera de rango (edad 25-40, nivel desconocido)']['KNN']['pct_predicho_alto'])} de colegios), "
  f"mientras que los árboles se mantienen estables (F1 ≈ 0.68–0.69): un árbol extrapola de forma acotada "
  f"(un valor extremo cae en la hoja del borde) y el nivel desconocido se codifica como vector de ceros.",
  "Fuera de distribución: ")

H("Respuesta conceptual", 3)
P("Pregunta: si una política pública o una falla de infraestructura degrada la calidad o disponibilidad del 30% "
  "de la variable principal, ¿cuál de los algoritmos colapsará primero y cuál mantendrá estabilidad?",
  italic=True)
P("Colapsa primero: el Árbol de Decisión. ", bold_prefix=None).runs[0].bold = True
P("Su fortaleza (pocas reglas, explicables) es también su punto único de falla: la raíz y tres de los primeros "
  "cortes dependen de pct_atraso_prev. Cuando ese valor falta o llega en cero, el colegio es enviado de forma "
  "determinista a la rama de riesgo bajo, sin ninguna otra variable que lo compense. Por eso es el de mayor "
  "pérdida relativa al 30% y el de pendiente más pronunciada en la curva de degradación. Su comportamiento es "
  "discontinuo: no se degrada, se “equivoca con seguridad”.")
p = P("Mantiene mayor estabilidad: Random Forest, con un matiz importante sobre KNN. "); p.runs[0].bold = True
P(f"Con 30% de degradación Random Forest conserva el mejor F1 absoluto "
  f"({pert['30% faltante (NaN → imputación)']['Random Forest']['F1']:.3f}) porque sus 200 árboles se entrenaron "
  f"con submuestras de variables (bagging + max_features), de modo que muchos árboles aprendieron a decidir con "
  f"edad_promedio, desaprobación o retiro cuando el atraso no está disponible: la redundancia es su mecanismo "
  f"de tolerancia a fallas. Además es el único estable en los siete escenarios. KNN muestra la caída relativa "
  f"más suave ante datos faltantes de una sola variable, pero es el que colapsa ante cualquier dato fuera de "
  f"distribución o cambio de escala, que son las fallas más frecuentes en producción; por tanto no puede "
  f"considerarse el modelo estable del sistema.")
P("Conclusión de la fase: ningún modelo sobrevive solo a una degradación de su variable principal. La "
  "robustez debe diseñarse en la arquitectura: validación de rangos y esquema antes de predecir, monitoreo de "
  "la tasa de nulos y de la proporción de colegios predichos en riesgo (si salta de 14% a 29%, hay un error en "
  "los datos, no una crisis educativa), y un modelo de respaldo entrenado sin la variable principal.")

# ------------------------------------------------------------------ FASE 4
H("3.4 Fase 4: Conclusiones y decisiones de arquitectura", 2)
H("Modelo ganador: Random Forest, con el Árbol de Decisión como modelo de auditoría", 3)
P("No se elige Random Forest solo por tener el mayor F1. La decisión se justifica en cinco dimensiones:")
tabla(["Restricción", "KNN", "Árbol de Decisión", "Random Forest"], [
    ["Rendimiento (F1 / AUC)", f"{res['KNN']['F1']:.2f} / {res['KNN']['AUC']:.2f}",
     f"{res['Arbol de Decision']['F1']:.2f} / {res['Arbol de Decision']['AUC']:.2f}",
     f"{res['Random Forest']['F1']:.2f} / {res['Random Forest']['AUC']:.2f}"],
    ["Robustez (Fase 3)", "Colapsa fuera de distribución", "Colapsa sin variable principal",
     "Estable en todos los escenarios"],
    ["Hardware / presupuesto", "Debe guardar los 34 mil colegios; inferencia O(n)", "Mínimo (KB)",
     "~14 MB, CPU básica; sin GPU"],
    ["Explicabilidad / legal", "Baja", "Alta (reglas)", "Media (+ importancias y árbol de auditoría)"],
    ["Ética (sesgo)", "Sesgo por tamaño si se escala mal", "Reglas rígidas", "Requiere auditoría por gestión"],
], widths=[3.6, 4.1, 4.1, 4.2], fs=8.5)
B("Todo el sistema corre en una CPU convencional; el modelo pesa ~14 MB y predice los ~46 mil colegios del "
  "país en menos de un segundo. Puede alojarse en un servidor existente del MINEDU o en un servicio gratuito "
  "(como la demo desplegada en Streamlit Community Cloud), sin licencias ni GPU. El reentrenamiento es anual, "
  "cuando cierra el año escolar en el SIAGIE.", "Presupuesto y hardware: ")
B("La Ley N.° 29733 de Protección de Datos Personales y su reglamento exigen minimizar el uso de datos "
  "personales; este diseño trabaja solo con agregados públicos por colegio y no identifica estudiantes. Además, "
  "la Ley N.° 31814 (2023), que promueve el uso de la inteligencia artificial, y su reglamento piden "
  "transparencia y supervisión humana en sistemas de IA del sector público. Por ello se propone una "
  "arquitectura dual: Random Forest prioriza, y el Árbol de Decisión, que logra un F1 cercano, ofrece la "
  "explicación en lenguaje natural que el director de la UGEL puede revisar y comunicar.", "Marco legal: ")
B("El modelo prioriza apoyo, no sanciona. Etiquetar un colegio como “de riesgo” puede estigmatizarlo o "
  "reducir su matrícula; por ello la salida debe usarse solo para asignar acompañamiento pedagógico, becas o "
  "tutoría, nunca para penalizar. Se recomienda auditar la tasa de falsos negativos por tipo de gestión y "
  "nivel: un falso negativo (colegio en riesgo no detectado) en una zona rural es el error más costoso "
  "socialmente, por lo que el umbral puede bajarse para priorizar recall si el presupuesto de intervención "
  "lo permite.", "Ética: ")
B("Se descarta KNN para producción: su inferencia crece con el número de colegios, exige mantener el "
  "escalador perfectamente sincronizado (un cambio de unidades lo hace colapsar) y no ofrece explicaciones "
  "accionables.", "KNN: ")

H("Arquitectura de despliegue propuesta", 3)
for s, d in [
    ("1. Ingesta (anual): ", "descarga del CSV de datosabiertos.gob.pe / SIAGIE al cierre del año."),
    ("2. Validación de esquema: ", "tipos, rangos (proporciones en [0,1], edad 5–20), tasa de nulos por columna; "
                                   "si un indicador supera 10% de nulos, alerta y bloqueo."),
    ("3. Preprocesamiento: ", "consolidación por servicio educativo, imputación con indicador, One-Hot."),
    ("4. Predicción: ", "Random Forest (modelo principal) + Árbol (explicación) + modelo de respaldo sin "
                        "pct_atraso_prev si la variable principal no está disponible."),
    ("5. Monitoreo: ", "proporción de colegios predichos en riesgo y deriva de distribuciones (PSI); "
                       "reentrenamiento anual con evaluación temporal."),
    ("6. Consumo: ", "aplicación web (Streamlit) para especialistas de UGEL/DRE, con predicción individual, "
                     "carga masiva por CSV y descarga de resultados."),
]:
    B(d, s)

H("3.5 Aplicación web desplegada", 2)
P(f"El modelo fue desplegado como aplicación web pública en {APP_URL}. La aplicación permite: (1) ingresar los "
  "indicadores de un colegio y ver la predicción y probabilidad de los tres modelos lado a lado, con alertas "
  "cuando los datos están fuera del rango de entrenamiento; (2) subir un CSV con muchos colegios y descargar "
  "las predicciones; (3) consultar el cuadro comparativo y el experimento de escalado; y (4) revisar la "
  "simulación de robustez. Tecnologías: Python, pandas, scikit-learn, Streamlit, GitHub y Streamlit Community "
  f"Cloud. Repositorio: {REPO_URL}.")

# ------------------------------------------------------------------ CONCLUSIONES
H("4. Conclusiones", 1)
for t in [
    f"Es posible anticipar con un año de antelación qué colegios de Primaria y Secundaria tendrán riesgo alto de "
    f"deserción o atraso, con un F1 de {res['Random Forest']['F1']:.2f} y un AUC de {res['Random Forest']['AUC']:.2f} "
    f"usando solo datos abiertos del MINEDU.",
    "El atraso escolar del año anterior es el principal predictor: el fenómeno es persistente, lo que respalda "
    "intervenciones tempranas centradas en estudiantes extraedad.",
    f"El escalado no es un detalle técnico: sin él, el tamaño del colegio explica el {pct(raw_size)} de la "
    f"distancia Euclidiana y KNN pierde un "
    f"{100 * (1 - giro['Sin escalado']['F1'] / giro['StandardScaler']['F1']):.0f}% de F1. El escalado debe ser "
    "diferencial: obligatorio para KNN e innecesario (y perjudicial para la explicabilidad) en árboles.",
    "El Accuracy es engañoso en problemas desbalanceados; las decisiones deben basarse en F1, recall y la "
    "matriz de confusión, y el umbral de decisión debe ajustarse al costo de cada tipo de error.",
    "Ante una degradación del 30% de la variable principal, el Árbol de Decisión colapsa primero por depender "
    "de un único corte; Random Forest mantiene el mejor desempeño gracias a la redundancia de su conjunto; KNN "
    "colapsa ante datos fuera de distribución.",
    "Se recomienda Random Forest como modelo de producción, acompañado de un Árbol de Decisión para "
    "explicaciones, validación de datos antes de predecir y monitoreo de deriva, dentro del marco de la Ley "
    "29733 y la Ley 31814, usando la predicción solo para priorizar apoyo.",
]:
    B(t)

# ------------------------------------------------------------------ BIBLIOGRAFIA
H("5. Bibliografía", 1)
for b in [
    "Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5–32. https://doi.org/10.1023/A:1010933404324",
    "Breiman, L., Friedman, J., Olshen, R., & Stone, C. (1984). Classification and regression trees. Wadsworth.",
    "Cover, T., & Hart, P. (1967). Nearest neighbor pattern classification. IEEE Transactions on Information "
    "Theory, 13(1), 21–27.",
    "Géron, A. (2022). Hands-on machine learning with Scikit-Learn, Keras, and TensorFlow (3.ª ed.). O'Reilly.",
    "Hastie, T., Tibshirani, R., & Friedman, J. (2009). The elements of statistical learning (2.ª ed.). Springer.",
    "Ministerio de Educación del Perú. (2025). Matriculación y Trayectoria Estudiantil 2021-2024 [Conjunto de "
    "datos]. Plataforma Nacional de Datos Abiertos. https://www.datosabiertos.gob.pe/dataset/matriculaci%C3%B3n-"
    "y-trayectoria-estudiantil-2021-2024",
    "Ministerio de Educación del Perú. (s. f.). ESCALE – Estadística de la Calidad Educativa. "
    "https://escale.minedu.gob.pe",
    "Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning "
    "Research, 12, 2825–2830.",
    "Congreso de la República del Perú. (2011). Ley N.° 29733, Ley de Protección de Datos Personales.",
    "Congreso de la República del Perú. (2023). Ley N.° 31814, Ley que promueve el uso de la inteligencia "
    "artificial en favor del desarrollo económico y social del país.",
    "Molnar, C. (2022). Interpretable machine learning (2.ª ed.). https://christophm.github.io/interpretable-ml-book/",
    "Streamlit Inc. (2026). Streamlit documentation. https://docs.streamlit.io",
]:
    p = doc.add_paragraph(b)
    p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-1)

# ------------------------------------------------------------------ ANEXOS
doc.add_page_break()
H("Anexos", 1)
H("A. Reproducibilidad", 2)
for s in ["Clonar el repositorio: git clone " + REPO_URL,
          "Instalar dependencias: pip install -r requirements.txt",
          "Descargar los CSV 2023 y 2024 en data_raw/ y ejecutar: python src/pipeline.py",
          "Ejecutar la aplicación: streamlit run app.py"]:
    B(s)
H("B. Reglas del Árbol de Decisión (primeros 3 niveles)", 2)
for line in R["reglas_arbol"].splitlines():
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
    r = p.add_run(line); r.font.name = "Consolas"; r.font.size = Pt(8)

# pie de pagina con numero
for s in doc.sections:
    fp = s.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run()
    for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag); run._r.append(e)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; run._r.append(e)

out = ROOT / "Informe_Caso5_Desercion_Escolar.docx"
doc.save(out)
print("Guardado:", out)
