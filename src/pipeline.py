"""
Caso 5 - Analisis de Trayectoria y Riesgo de Desercion Escolar (MINEDU - SIAGIE)
Pipeline completo: Fase 1 (preprocesamiento), Fase 2 (comparativo), Fase 3 (perturbacion).

Diseno temporal:
  - Unidad de analisis: servicio educativo (cod_mod + anexo + nivel) de Primaria y Secundaria.
  - Predictores: indicadores del anio 2023 (+ matricula 2024, conocida al inicio del anio).
  - Objetivo: riesgo_alto en 2024 = tasa de retiro >= 3%  o  tasa de atraso escolar >= 10%.
Uso:  python src/pipeline.py
"""
import json
import time
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (MinMaxScaler, OneHotEncoder, RobustScaler,
                                   StandardScaler, FunctionTransformer)
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
OUT = ROOT / "outputs"
FIG = OUT / "figures"
MODELS = ROOT / "models"
for p in (OUT, FIG, MODELS, ROOT / "data"):
    p.mkdir(parents=True, exist_ok=True)

SEED = 42
UMBRAL_RETIRO = 0.03
UMBRAL_ATRASO = 0.10
MIN_ESTUDIANTES = 10

NUM_FEATS = [
    "matricula_2024", "var_matricula", "matricula_2023", "edad_promedio",
    "pct_mujer", "pct_discapacidad", "pct_extranjeros", "pct_sin_dni",
    "pct_desaprobado", "pct_recuperacion", "pct_retiro_prev", "pct_atraso_prev",
]
CAT_FEATS = ["gestion", "nivel"]
FEATS = NUM_FEATS + CAT_FEATS
TARGET = "riesgo_alto"
sns.set_theme(style="whitegrid")


# ---------------------------------------------------------------- FASE 1
def cargar(anio: int) -> pd.DataFrame:
    return pd.read_csv(RAW / f"Matriculacion_y_Trayectoria_Estudiantil_{anio}.csv",
                       low_memory=False)


def agregar(df: pd.DataFrame) -> pd.DataFrame:
    df = df[df.dsc_nivel.isin(["Primaria", "Secundaria"])].copy()
    df["edad_x_tot"] = df["Edad"].fillna(df["Edad"].median()) * df["TotalEstudiantes"]
    g = df.groupby(["cod_mod", "anexo", "dsc_nivel"]).agg(
        nombre=("Nombre", "first"), gestion=("gestion", "first"),
        tot=("TotalEstudiantes", "sum"), edad_x_tot=("edad_x_tot", "sum"),
        mujer=("Mujer", "sum"), disc=("Discapacidad", "sum"),
        extr=("Extranjeros", "sum"), venez=("Venezolanos", "sum"),
        nodni=("No_DNI", "sum"), desap=("Desaprobado", "sum"),
        recup=("RequiereRecuperacion", "sum"), ret=("Retirado", "sum"),
        atr=("tot_atraso", "sum"),
    ).reset_index()
    g["extr"] = g["extr"] + g["venez"]
    return g


def construir_dataset():
    raw24 = cargar(2024)
    raw23 = cargar(2023)
    info_raw = {
        "filas_2024": int(raw24.shape[0]), "columnas": int(raw24.shape[1]),
        "filas_2023": int(raw23.shape[0]),
        "columnas_lista": list(raw24.columns),
        "nulos_2024": {k: int(v) for k, v in raw24.isna().sum().items() if v > 0},
        "niveles_2024": raw24.dsc_nivel.value_counts().to_dict(),
        "gestion_2024": raw24.gestion.value_counts().to_dict(),
        "describe_2024": raw24.describe().T.round(3).to_dict(orient="index"),
    }
    a24, a23 = agregar(raw24), agregar(raw23)
    key = ["cod_mod", "anexo", "dsc_nivel"]
    m = a23.merge(a24[key + ["tot", "ret", "atr"]], on=key, how="right",
                  suffixes=("_23", "_24"))
    info_raw["servicios_2024"] = int(len(a24))
    info_raw["servicios_con_historia"] = int(m["tot_23"].notna().sum())

    d = pd.DataFrame({
        "cod_mod": m.cod_mod, "anexo": m.anexo, "nombre": m.nombre,
        "nivel": m.dsc_nivel, "gestion": m.gestion,
        "matricula_2024": m.tot_24, "matricula_2023": m.tot_23,
    })
    t23 = m.tot_23
    d["var_matricula"] = (m.tot_24 - t23) / t23
    d["edad_promedio"] = m.edad_x_tot / t23
    d["pct_mujer"] = m.mujer / t23
    d["pct_discapacidad"] = m.disc / t23
    d["pct_extranjeros"] = m.extr / t23
    d["pct_sin_dni"] = m.nodni / t23
    d["pct_desaprobado"] = m.desap / t23
    d["pct_recuperacion"] = m.recup / t23
    d["pct_retiro_prev"] = m.ret_23 / t23
    d["pct_atraso_prev"] = m.atr_23 / t23
    d["tasa_retiro_2024"] = m.ret_24 / m.tot_24
    d["tasa_atraso_2024"] = m.atr_24 / m.tot_24
    d[TARGET] = ((d.tasa_retiro_2024 >= UMBRAL_RETIRO) |
                 (d.tasa_atraso_2024 >= UMBRAL_ATRASO)).astype(int)

    limpieza = {"inicial": int(len(d))}
    d = d[d.matricula_2024 >= MIN_ESTUDIANTES]
    limpieza["tras_min_estudiantes"] = int(len(d))
    # servicios nuevos (sin 2023): matricula_2023 NaN -> se conservan, se imputan (datos dispersos)
    limpieza["sin_historia_2023"] = int(d.matricula_2023.isna().sum())
    # nombres de gestion nulos en servicios nuevos: tomar de 2024
    g24 = a24.set_index(key)["gestion"]
    n24 = a24.set_index(key)["nombre"]
    idx = pd.MultiIndex.from_frame(d[["cod_mod", "anexo", "nivel"]])
    d["gestion"] = d["gestion"].fillna(pd.Series(g24.reindex(idx).values, index=d.index))
    d["nombre"] = d["nombre"].fillna(pd.Series(n24.reindex(idx).values, index=d.index))
    # tasas imposibles (>1) por inconsistencias de registro -> recorte
    pct_cols = [c for c in NUM_FEATS if c.startswith("pct_")]
    fuera = int((d[pct_cols] > 1).sum().sum())
    d[pct_cols] = d[pct_cols].clip(0, 1)
    d["var_matricula"] = d["var_matricula"].clip(-1, 5)
    limpieza["valores_pct_recortados"] = fuera
    limpieza["duplicados"] = int(d.duplicated(["cod_mod", "anexo", "nivel"]).sum())
    limpieza["final"] = int(len(d))
    limpieza["prevalencia_riesgo_alto"] = float(d[TARGET].mean())
    limpieza["nulos_por_variable"] = {c: int(v) for c, v in d[NUM_FEATS].isna().sum().items()}
    return d.reset_index(drop=True), info_raw, limpieza


def fig_correlacion(d):
    cols = NUM_FEATS + ["tasa_retiro_2024", "tasa_atraso_2024", TARGET]
    corr = d[cols].corr(method="spearman")
    plt.figure(figsize=(11, 9))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0,
                annot_kws={"size": 7}, cbar_kws={"shrink": .8})
    plt.title("Matriz de correlación (Spearman) - servicios educativos 2023→2024")
    plt.tight_layout()
    plt.savefig(FIG / "correlacion.png", dpi=150)
    plt.close()
    return corr


def fig_distribuciones(d):
    fig, ax = plt.subplots(1, 3, figsize=(14, 3.6))
    ax[0].hist(d.matricula_2024, bins=60, color="#2a6f97"); ax[0].set_title("Matrícula 2024 (conteo)")
    ax[1].hist(d.edad_promedio.dropna(), bins=60, color="#61a5c2"); ax[1].set_title("Edad promedio (años)")
    ax[2].hist(d.pct_atraso_prev.dropna(), bins=60, color="#c1121f"); ax[2].set_title("% atraso 2023 (proporción)")
    fig.suptitle("Escalas heterogéneas de las variables")
    plt.tight_layout(); plt.savefig(FIG / "escalas.png", dpi=150); plt.close()


# ------------------------------------------------------ preprocesadores
def ohe():
    return OneHotEncoder(handle_unknown="ignore", sparse_output=False)


def prep_escalado(scaler):
    """Para KNN: imputacion + escalado (sensible a la magnitud)."""
    num = Pipeline([("imp", SimpleImputer(strategy="median", add_indicator=True)),
                    ("sc", scaler)])
    return ColumnTransformer([("num", num, NUM_FEATS), ("cat", ohe(), CAT_FEATS)])


def prep_arbol():
    """Para Arbol/RF: imputacion sin escalado (invariantes a transformaciones monotonas)."""
    num = SimpleImputer(strategy="median", add_indicator=True)
    return ColumnTransformer([("num", num, NUM_FEATS), ("cat", ohe(), CAT_FEATS)])


def identity():
    return FunctionTransformer(lambda x: x, feature_names_out="one-to-one")


def modelos():
    return {
        "KNN": Pipeline([("prep", prep_escalado(StandardScaler())),
                         ("clf", KNeighborsClassifier(n_neighbors=15, weights="distance"))]),
        "Arbol de Decision": Pipeline([("prep", prep_arbol()),
                                       ("clf", DecisionTreeClassifier(max_depth=6, min_samples_leaf=50,
                                                                      class_weight="balanced",
                                                                      random_state=SEED))]),
        "Random Forest": Pipeline([("prep", prep_arbol()),
                                   ("clf", RandomForestClassifier(n_estimators=200, max_depth=14,
                                                                  min_samples_leaf=5,
                                                                  class_weight="balanced_subsample",
                                                                  n_jobs=-1, random_state=SEED))]),
    }


def metricas(y, yp, proba=None):
    r = {"Accuracy": accuracy_score(y, yp), "Precision": precision_score(y, yp, zero_division=0),
         "Recall": recall_score(y, yp, zero_division=0), "F1": f1_score(y, yp, zero_division=0)}
    if proba is not None:
        r["AUC"] = roc_auc_score(y, proba)
    return {k: round(float(v), 4) for k, v in r.items()}


def umbral_optimo(model, X, y):
    """Umbral de decision que maximiza F1 en validacion (para clases desbalanceadas)."""
    p = model.predict_proba(X)[:, 1]
    best = max(np.arange(0.1, 0.9, 0.02), key=lambda t: f1_score(y, (p >= t).astype(int)))
    return float(round(best, 2))


# ---------------------------------------------------------------- MAIN
def main():
    t0 = time.time()
    d, info_raw, limpieza = construir_dataset()
    d.to_csv(ROOT / "data" / "dataset_modelo.csv", index=False)
    print("Dataset:", d.shape, "prevalencia:", round(d[TARGET].mean(), 3))
    corr = fig_correlacion(d)
    fig_distribuciones(d)

    X, y = d[FEATS], d[TARGET]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=SEED)
    X_fit, X_val, y_fit, y_val = train_test_split(X_tr, y_tr, test_size=0.2, stratify=y_tr,
                                                  random_state=SEED)

    # --- Ajuste de hiperparametros (CV estratificada sobre una muestra para KNN, que es costoso)
    cv = StratifiedKFold(3, shuffle=True, random_state=SEED)
    tuning = {}
    base = modelos()
    grids = {"KNN": {"clf__n_neighbors": [5, 15, 31, 51]},
             "Arbol de Decision": {"clf__max_depth": [4, 6, 8, 12, None]},
             "Random Forest": {"clf__max_depth": [8, 14, None], "clf__n_estimators": [100, 200]}}
    samp = X_fit.sample(min(15000, len(X_fit)), random_state=SEED)
    for name, m in base.items():
        gs = GridSearchCV(m, grids[name], scoring="f1", cv=cv, n_jobs=-1)
        Xs = samp if name == "KNN" else X_fit
        gs.fit(Xs, y_fit.loc[Xs.index])
        base[name] = gs.best_estimator_
        tuning[name] = {"best_params": {k: (None if v is None else v) for k, v in gs.best_params_.items()},
                        "cv_f1": round(float(gs.best_score_), 4),
                        "grid": {k: [str(x) for x in v] for k, v in grids[name].items()},
                        "cv_resultados": [round(float(s), 4) for s in gs.cv_results_["mean_test_score"]]}
        print(name, tuning[name]["best_params"], tuning[name]["cv_f1"])

    # --- FASE 2: entrenamiento final, umbral, metricas y tiempos
    resultados, umbrales, cms = {}, {}, {}
    explic = {"KNN": "Bajo", "Arbol de Decision": "Alto", "Random Forest": "Medio"}
    for name, m in base.items():
        m.fit(X_fit, y_fit)
        umbrales[name] = umbral_optimo(m, X_val, y_val)
        t1 = time.perf_counter(); m.fit(X_tr, y_tr); t_train = time.perf_counter() - t1
        t1 = time.perf_counter(); p = m.predict_proba(X_te)[:, 1]; t_inf = time.perf_counter() - t1
        yp = (p >= umbrales[name]).astype(int)
        r = metricas(y_te, yp, p)
        r.update({"t_entrenamiento_s": round(t_train, 3), "t_inferencia_s": round(t_inf, 3),
                  "t_inferencia_ms_por_registro": round(1000 * t_inf / len(X_te), 4),
                  "umbral": umbrales[name], "Explicabilidad": explic[name]})
        # metricas con umbral 0.5 (referencia)
        r["F1_umbral_05"] = round(float(f1_score(y_te, (p >= .5).astype(int))), 4)
        resultados[name] = r
        cms[name] = confusion_matrix(y_te, yp).tolist()
        joblib.dump(m, MODELS / f"{name.replace(' ', '_').lower()}.joblib", compress=3)
        print(name, r)

    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    for a, (name, cm) in zip(ax, cms.items()):
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=a,
                    xticklabels=["Bajo", "Alto"], yticklabels=["Bajo", "Alto"])
        a.set_title(name); a.set_xlabel("Predicho"); a.set_ylabel("Real")
    plt.tight_layout(); plt.savefig(FIG / "matrices_confusion.png", dpi=150); plt.close()

    # Importancias (RF) y reglas del arbol
    rf = base["Random Forest"]
    fn = rf.named_steps["prep"].get_feature_names_out()
    imp = pd.Series(rf.named_steps["clf"].feature_importances_, index=fn).sort_values(ascending=False)
    imp.index = [i.replace("num__", "").replace("cat__", "") for i in imp.index]
    imp.head(15).iloc[::-1].plot.barh(figsize=(8, 5), color="#2a6f97")
    plt.title("Importancia de variables - Random Forest"); plt.tight_layout()
    plt.savefig(FIG / "importancia_rf.png", dpi=150); plt.close()
    from sklearn.tree import export_text, plot_tree
    tree = base["Arbol de Decision"]
    tfn = [i.replace("num__", "").replace("cat__", "") for i in tree.named_steps["prep"].get_feature_names_out()]
    reglas = export_text(tree.named_steps["clf"], feature_names=tfn, max_depth=3)
    plt.figure(figsize=(18, 8))
    plot_tree(tree.named_steps["clf"], feature_names=tfn, max_depth=3, filled=True,
              class_names=["Bajo", "Alto"], fontsize=7, impurity=False, proportion=True)
    plt.tight_layout(); plt.savefig(FIG / "arbol.png", dpi=130); plt.close()

    # --- GIRO DE INGENIERIA: escalado y distorsion euclidiana en KNN
    k_best = base["KNN"].named_steps["clf"].n_neighbors
    escalados = {"Sin escalado": identity(), "StandardScaler": StandardScaler(),
                 "MinMaxScaler": MinMaxScaler(), "RobustScaler": RobustScaler()}
    giro = {}
    for nm, sc in escalados.items():
        mk = Pipeline([("prep", prep_escalado(sc)),
                       ("clf", KNeighborsClassifier(n_neighbors=k_best, weights="distance"))])
        mk.fit(X_tr, y_tr)
        p = mk.predict_proba(X_te)[:, 1]
        giro[nm] = metricas(y_te, (p >= umbrales["KNN"]).astype(int), p)
    # Contribucion de cada variable a la distancia euclidiana al cuadrado (sin escalar vs escalado)
    imp_num = SimpleImputer(strategy="median").fit(X_tr[NUM_FEATS])
    A = imp_num.transform(X_tr[NUM_FEATS].sample(3000, random_state=1))
    B = imp_num.transform(X_tr[NUM_FEATS].sample(3000, random_state=2))
    contrib_raw = ((A - B) ** 2).mean(0); contrib_raw = contrib_raw / contrib_raw.sum()
    ss = StandardScaler().fit(imp_num.transform(X_tr[NUM_FEATS]))
    As, Bs = ss.transform(A), ss.transform(B)
    contrib_sc = ((As - Bs) ** 2).mean(0); contrib_sc = contrib_sc / contrib_sc.sum()
    contrib = pd.DataFrame({"Sin escalado": contrib_raw, "StandardScaler": contrib_sc}, index=NUM_FEATS)
    giro["contribucion_distancia"] = contrib.round(5).to_dict()
    # vecinos de un colegio ejemplo de riesgo alto
    ej = X_te[y_te == 1].iloc[0:1]
    vec = {}
    for nm, sc in [("Sin escalado", identity()), ("StandardScaler", StandardScaler())]:
        pr = prep_escalado(sc).fit(X_tr)
        from sklearn.neighbors import NearestNeighbors
        nn = NearestNeighbors(n_neighbors=5).fit(pr.transform(X_tr))
        _, idx = nn.kneighbors(pr.transform(ej))
        vv = X_tr.iloc[idx[0]][["matricula_2024", "edad_promedio", "pct_atraso_prev", "pct_retiro_prev"]].copy()
        vv["riesgo_real"] = y_tr.iloc[idx[0]].values
        vec[nm] = vv.round(3).to_dict(orient="records")
    giro["ejemplo_colegio"] = ej[["matricula_2024", "edad_promedio", "pct_atraso_prev", "pct_retiro_prev"]].round(3).to_dict(orient="records")[0]
    giro["vecinos"] = vec
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
    contrib.sort_values("Sin escalado").plot.barh(ax=ax[0], color=["#c1121f", "#2a6f97"])
    ax[0].set_title("Aporte de cada variable a la distancia euclidiana²"); ax[0].set_xlabel("proporción")
    gdf = pd.DataFrame({k: v for k, v in giro.items() if k in escalados}).T[["Accuracy", "Precision", "Recall", "F1"]]
    gdf.plot.bar(ax=ax[1], rot=0, colormap="viridis"); ax[1].set_ylim(0, 1)
    ax[1].set_title(f"KNN (k={k_best}) según estrategia de escalado")
    plt.tight_layout(); plt.savefig(FIG / "knn_escalado.png", dpi=150); plt.close()
    print("Giro:", {k: v for k, v in giro.items() if k in escalados})

    # --- FASE 3: perturbacion y robustez
    var_principal = imp.index[0] if imp.index[0] in NUM_FEATS else "pct_atraso_prev"
    rng = np.random.default_rng(SEED)
    n = len(X_te)
    idx30 = rng.choice(n, int(0.3 * n), replace=False)

    def escenario(nombre):
        Xp = X_te.copy()
        col = Xp.columns.get_loc(var_principal)
        if nombre == "Base (sin perturbación)":
            pass
        elif nombre == "30% faltante (NaN → imputación)":
            Xp.iloc[idx30, col] = np.nan
        elif nombre == "30% con ruido ±50%":
            Xp.iloc[idx30, col] = (Xp.iloc[idx30, col] * rng.uniform(.5, 1.5, len(idx30))).clip(0, 1)
        elif nombre == "30% en ceros (falla de reporte)":
            Xp.iloc[idx30, col] = 0.0
        elif nombre == "30% error de unidades (×100)":
            Xp.iloc[idx30, col] = Xp.iloc[idx30, col] * 100
        elif nombre == "Colegios inflados (matrícula ×10)":
            Xp["matricula_2024"] = Xp["matricula_2024"] * 10
            Xp["matricula_2023"] = Xp["matricula_2023"] * 10
        elif nombre == "Fuera de rango (edad 25-40, nivel desconocido)":
            Xp["edad_promedio"] = rng.uniform(25, 40, n)
            Xp["nivel"] = "Básica Alternativa"
        return Xp

    esc = ["Base (sin perturbación)", "30% faltante (NaN → imputación)", "30% con ruido ±50%",
           "30% en ceros (falla de reporte)", "30% error de unidades (×100)",
           "Colegios inflados (matrícula ×10)", "Fuera de rango (edad 25-40, nivel desconocido)"]
    pert = {}
    for e in esc:
        Xp = escenario(e)
        pert[e] = {}
        for name, m in base.items():
            p = m.predict_proba(Xp)[:, 1]
            yp = (p >= umbrales[name]).astype(int)
            r = metricas(y_te, yp)
            r["pct_predicho_alto"] = round(float(yp.mean()), 4)
            pert[e][name] = r
    # curva de degradacion: fraccion afectada 0..60% (faltantes)
    curva = {}
    for frac in [0, .1, .2, .3, .4, .5, .6]:
        Xp = X_te.copy()
        ii = rng.choice(n, int(frac * n), replace=False)
        Xp.iloc[ii, Xp.columns.get_loc(var_principal)] = np.nan
        curva[frac] = {name: round(float(f1_score(y_te, (m.predict_proba(Xp)[:, 1] >= umbrales[name]).astype(int))), 4)
                       for name, m in base.items()}
    pdf = pd.DataFrame({e: {k: v["F1"] for k, v in r.items()} for e, r in pert.items()}).T
    fig, ax = plt.subplots(1, 2, figsize=(14, 4.8))
    pdf.plot.barh(ax=ax[0], colormap="Set2"); ax[0].set_xlabel("F1"); ax[0].invert_yaxis()
    ax[0].set_title(f"F1 por escenario de falla (variable principal: {var_principal})")
    cdf = pd.DataFrame(curva).T
    cdf.plot(ax=ax[1], marker="o"); ax[1].set_xlabel(f"fracción de '{var_principal}' no disponible")
    ax[1].set_ylabel("F1"); ax[1].set_title("Curva de degradación"); ax[1].axvline(.3, ls="--", c="gray")
    plt.tight_layout(); plt.savefig(FIG / "perturbacion.png", dpi=150); plt.close()

    reporte = {
        "info_raw": info_raw, "limpieza": limpieza, "tuning": tuning, "resultados": resultados,
        "matrices_confusion": cms, "giro_escalado": giro, "perturbacion": pert,
        "curva_degradacion": {str(k): v for k, v in curva.items()},
        "variable_principal": var_principal, "importancias_rf": imp.round(4).to_dict(),
        "reglas_arbol": reglas, "corr_target": corr[TARGET].round(3).to_dict(),
        "corr_top_pares": corr.where(np.triu(np.ones(corr.shape), 1).astype(bool)).stack()
            .abs().sort_values(ascending=False).head(10).round(3).reset_index()
            .values.tolist(),
        "n_train": int(len(X_tr)), "n_test": int(len(X_te)),
        "umbrales_target": {"retiro": UMBRAL_RETIRO, "atraso": UMBRAL_ATRASO},
        "features": {"num": NUM_FEATS, "cat": CAT_FEATS},
        "describe_modelo": d[NUM_FEATS].describe().T.round(4).to_dict(orient="index"),
        "tiempo_total_s": round(time.time() - t0, 1),
    }
    (OUT / "reporte.json").write_text(json.dumps(reporte, ensure_ascii=False, indent=2, default=str))
    meta = {"umbrales": umbrales, "features": {"num": NUM_FEATS, "cat": CAT_FEATS},
            "resultados": resultados, "variable_principal": var_principal,
            "gestion": sorted(d.gestion.dropna().unique().tolist()),
            "medianas": d[NUM_FEATS].median().round(4).to_dict(),
            "umbrales_target": reporte["umbrales_target"], "perturbacion": pert,
            "giro": {k: v for k, v in giro.items() if k in escalados}}
    (MODELS / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print("Listo en", reporte["tiempo_total_s"], "s")


if __name__ == "__main__":
    main()
