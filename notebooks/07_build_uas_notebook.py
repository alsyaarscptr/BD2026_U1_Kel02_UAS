from pathlib import Path
import nbformat as nbf

ROOT = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")
OUT = ROOT / "notebooks" / "BD2026_U1_Kel02_UAS_Colab.ipynb"

nb = nbf.v4.new_notebook()
nb.metadata = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.11"},
    "colab": {"provenance": []},
}
cells = []

cells.append(nbf.v4.new_markdown_cell(r"""# UAS Big Data — Perbandingan Model dan Skenario Pemrosesan

**Kelompok 02 | Kelas U1**
**Anggota:** Alsya Arisca Putri (240705067), Salsabila Asy Syifa (240706035), Dayan Fhuri (240705121), Nazwa Salsabila (240705139)
**Dosen:** Dr. Muhammad Chaidir, S.Kom., M.Kom.

Notebook ini adalah **skeleton eksperimen UAS** yang melanjutkan Gold UTS. Isinya:
1. Memuat Gold train/test (split patient-level) dan memeriksa keseimbangan kelas.
2. Menyiapkan preprocessing bersama + bobot kelas.
3. Men-tuning 4 model: Logistic Regression, Decision Tree, Random Forest, GBT.
4. Mengevaluasi sekali di test set: accuracy, precision/recall/F1 per kelas, ROC-AUC, PR-AUC, waktu.
5. Benchmark pemrosesan: CSV vs Parquet; pandas+scikit-learn vs PySpark+MLlib (Logistic Regression) pada subset 10/25/50/100%.
6. Menyimpan hasil ke `reports/` dengan akhiran `_smoke` saat mode smoke.

**Cara pakai:** Jalankan **Run all** dengan `SMOKE_TEST=True` (1% data, grid kecil). Setelah lolos, ubah `SMOKE_TEST=False` untuk run final. Jangan laporkan angka smoke test ke laporan/slide.

Desain lengkap: `docs/uas_experiment_design.md`.""" ))

cells.append(nbf.v4.new_markdown_cell(r"""## Desain eksperimen (ringkas)

| Model | Kelas MLlib | Ruang tuning | Tetap |
|---|---|---|---|
| Logistic Regression | `LogisticRegression` | `regParam` [0.01, 0.1]; `elasticNetParam` [0.0, 0.5] | `maxIter=50`, `weightCol` |
| Decision Tree | `DecisionTreeClassifier` | `maxDepth` [5, 10]; `minInstancesPerNode` [5, 20] | `seed=42`, `weightCol` |
| Random Forest | `RandomForestClassifier` | `numTrees` [50, 100]; `maxDepth` [5, 10] | `minInstancesPerNode=5`, `seed=42`, `weightCol` |
| GBT | `GBTClassifier` | `maxIter` [20, 50]; `maxDepth` [3, 5] | `stepSize=0.1`, `seed=42`, `weightCol` |

- Tuning: `ParamGridBuilder` + `TrainValidationSplit` (80/20, seed 42, parallelism 2), metrik **PR-AUC**.
- Test set hanya dipakai sekali setelah model terbaik dipilih.
- Metrik: accuracy, weighted P/R/F1, P/R/F1 positif dan negatif, specificity, ROC-AUC, PR-AUC, confusion matrix, waktu, hyperparameter terbaik.
- Pemrosesan A: CSV vs Parquet (baca + count + groupBy; 3 run; ukuran file).
- Pemrosesan B: pandas+scikit-learn vs PySpark+MLlib, Logistic Regression, subset 10/25/50/100%, 3 run, mean±std.""" ))

cells.append(nbf.v4.new_code_cell(r"""import sys, os, subprocess, platform, json, time, shutil, re, inspect
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    display
except NameError:
    def display(x):
        print(x)

IN_COLAB = "google.colab" in sys.modules
print("Runtime:", "Google Colab" if IN_COLAB else "Local")
print("Python:", sys.version)

if IN_COLAB:
    # PySpark 4 membutuhkan Java 17+.
    subprocess.run(
        "apt-get update -qq && apt-get install -y -qq openjdk-17-jdk-headless",
        shell=True,
        check=False,
    )
    os.environ["JAVA_HOME"] = "/usr/lib/jvm/java-17-openjdk-amd64"
    os.environ["PATH"] = os.environ["JAVA_HOME"] + "/bin:" + os.environ.get("PATH", "")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pyspark==4.0.0"], check=True)

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
print("JAVA_HOME:", os.environ.get("JAVA_HOME", "(not set)"))
"""))

cells.append(nbf.v4.new_code_cell(r"""if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
    BASE = Path("/content/drive/MyDrive/Mini_Project")
else:
    BASE = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")

RAW_DIR = BASE / "dataset" / "raw"
PROCESSED = BASE / "dataset" / "processed"
REPORTS = BASE / "reports"
FIG_DIR = REPORTS / "figures"
TABLE_DIR = REPORTS / "tables"
ARTIFACT_DIR = REPORTS / "artifacts"

for p in (RAW_DIR, FIG_DIR, TABLE_DIR, ARTIFACT_DIR):
    p.mkdir(parents=True, exist_ok=True)

if not IN_COLAB:
    hadoop_home = BASE / "tools" / "hadoop"
    if (hadoop_home / "bin" / "winutils.exe").exists():
        os.environ["HADOOP_HOME"] = str(hadoop_home)
        os.environ["hadoop.home.dir"] = str(hadoop_home)
        os.environ["PATH"] = str(hadoop_home / "bin") + os.pathsep + os.environ.get("PATH", "")
        print("HADOOP_HOME:", hadoop_home)

# ====== KONFIGURASI ======
# True  -> 1% data, grid 1 kombinasi/model, subset 10%/25%; hanya validasi kode.
# False -> full run untuk hasil final.
SMOKE_TEST = False
RUN_MODELS = True
RUN_PROCESSING = True
RUN_SKLEARN_BENCH = True

SEED = 42
SMOKE_FRACTION = 0.01
SUFFIX = "_smoke" if SMOKE_TEST else ""
PROC_FRACTIONS = [0.10, 0.25] if SMOKE_TEST else [0.10, 0.25, 0.50, 1.00]
N_RUNS = 3
print("BASE:", BASE)
print("SMOKE_TEST:", SMOKE_TEST, "| SUFFIX:", SUFFIX)

numeric_cols = [
    "age_numeric", "time_in_hospital", "num_lab_procedures", "num_procedures",
    "num_medications", "number_outpatient", "number_emergency", "number_inpatient",
    "number_diagnoses",
]
categorical_cols = [
    "admission_type_id", "discharge_disposition_id", "admission_source_id",
    "max_glu_serum", "A1Cresult", "metformin", "repaglinide", "nateglinide",
    "chlorpropamide", "glimepiride", "acetohexamide", "glipizide", "glyburide",
    "tolbutamide", "pioglitazone", "rosiglitazone", "acarbose", "miglitol",
    "troglitazone", "tolazamide", "insulin", "glyburide-metformin",
    "glipizide-metformin", "glimepiride-pioglitazone", "metformin-rosiglitazone",
    "metformin-pioglitazone", "change", "diabetesMed",
    "diag_1_group", "diag_2_group", "diag_3_group",
]
"""))

cells.append(nbf.v4.new_code_cell(r"""from pyspark.sql import SparkSession
from pyspark.sql import functions as F

os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
spark = (
    SparkSession.builder
    .appName("UAS Diabetes Readmission - Colab")
    .master("local[*]")
    .config("spark.driver.memory", "4g")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.ui.enabled", "false")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("ERROR")
print("Spark:", spark.version)
print("Cores:", spark.sparkContext.defaultParallelism)
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 1. Memuat Gold UTS

Gold sudah berisi split patient-level 80/20. Jika folder Gold belum ada, notebook mencoba membangunnya dari `dataset/raw/diabetic_data.csv` (atau mencoba unduhan UCI dengan fallback). Jika raw CSV juga belum ada, unggah `diabetic_data.csv` ke `dataset/raw` atau ke root Drive.""" ))

cells.append(nbf.v4.new_code_cell(r"""import urllib.request, zipfile

UCI_URL = "https://archive.ics.uci.edu/static/public/296/diabetes+130+us+hospitals+for+years+1999-2008.zip"

def ensure_raw_csv():
    for candidate in (RAW_DIR / "diabetic_data.csv", BASE / "diabetic_data.csv"):
        if candidate.exists():
            return candidate
    zip_path = RAW_DIR / "diabetes_130_us_hospitals_source.zip"
    if zip_path.exists():
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(RAW_DIR)
        if (RAW_DIR / "diabetic_data.csv").exists():
            return RAW_DIR / "diabetic_data.csv"
    print("Mencoba mengunduh dataset UCI ...")
    try:
        req = urllib.request.Request(UCI_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as r, open(zip_path, "wb") as f:
            shutil.copyfileobj(r, f)
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(RAW_DIR)
    except Exception as e:
        raise FileNotFoundError(
            f"Gagal mengunduh dataset ({e}). Jika UCI 404, unggah diabetic_data.csv ke {RAW_DIR} atau ke root Drive."
        )
    if not (RAW_DIR / "diabetic_data.csv").exists():
        raise FileNotFoundError("diabetic_data.csv tidak ditemukan setelah ekstraksi.")
    return RAW_DIR / "diabetic_data.csv"

def prepare_gold_from_raw(csv_path):
    raw_df = spark.read.csv(str(csv_path), header=True, inferSchema=True)
    model_raw = raw_df.drop("weight", "payer_code", "medical_specialty", "examide", "citoglipton")
    model_raw = model_raw.dropDuplicates(["encounter_id"])
    invalid_reason = (
        F.when(F.col("discharge_disposition_id").isin(11, 13, 14, 19, 20, 21), F.lit("expired_or_hospice"))
        .when(~F.col("gender").isin("Male", "Female"), F.lit("invalid_gender"))
        .when(~F.col("time_in_hospital").between(1, 14), F.lit("invalid_length_of_stay"))
        .when(F.col("readmitted").isNull(), F.lit("missing_target"))
    )
    validated = model_raw.withColumn("quarantine_reason", invalid_reason)
    clean_df = validated.filter(F.col("quarantine_reason").isNull()).drop("quarantine_reason")
    quarantine_df = validated.filter(F.col("quarantine_reason").isNotNull())

    age_map = {
        "[0-10)": 5, "[10-20)": 15, "[20-30)": 25, "[30-40)": 35, "[40-50)": 45,
        "[50-60)": 55, "[60-70)": 65, "[70-80)": 75, "[80-90)": 85, "[90-100)": 95,
    }
    age_expr = None
    for key, value in age_map.items():
        age_expr = F.when(F.col("age") == key, F.lit(value)) if age_expr is None else age_expr.when(F.col("age") == key, F.lit(value))
    age_expr = age_expr.otherwise(F.lit(None))

    def diag_group(column_name):
        raw_code = F.regexp_extract(F.col(column_name), r"^(\d{1,3})", 1)
        code = F.when(raw_code == "", F.lit(None)).otherwise(raw_code).cast("int")
        return (
            F.when(code.isNull(), F.lit("Other"))
            .when(code == 250, F.lit("Diabetes"))
            .when(code.between(390, 459), F.lit("Circulatory"))
            .when(code.between(460, 519), F.lit("Respiratory"))
            .when(code.between(520, 579), F.lit("Digestive"))
            .when(code.between(580, 629), F.lit("Genitourinary"))
            .when(code.between(710, 739), F.lit("Musculoskeletal"))
            .when(code.between(800, 999), F.lit("Injury"))
            .otherwise(F.lit("Other"))
        )

    clean_df = (
        clean_df.withColumn("label", F.when(F.col("readmitted") == "<30", F.lit(1)).otherwise(F.lit(0)))
        .withColumn("age_numeric", age_expr)
        .withColumn("diag_1_group", diag_group("diag_1"))
        .withColumn("diag_2_group", diag_group("diag_2"))
        .withColumn("diag_3_group", diag_group("diag_3"))
    )
    clean_df.write.mode("overwrite").parquet(str(PROCESSED / "silver"))
    quarantine_df.write.mode("overwrite").parquet(str(PROCESSED / "quarantine"))

    gold_df = clean_df.select(
        "encounter_id", "patient_nbr", "label", *numeric_cols, *categorical_cols
    ).withColumn(
        "split_bucket", F.pmod(F.hash(F.col("patient_nbr"), F.lit(42)), F.lit(100))
    )
    gold_df.write.mode("overwrite").parquet(str(PROCESSED / "gold"))
    train_df = gold_df.filter(F.col("split_bucket") < 80).drop("split_bucket")
    test_df = gold_df.filter(F.col("split_bucket") >= 80).drop("split_bucket")
    train_df.write.mode("overwrite").parquet(str(PROCESSED / "gold_train"))
    test_df.write.mode("overwrite").parquet(str(PROCESSED / "gold_test"))
    print("Gold dibuat:", train_df.count(), "train |", test_df.count(), "test")

gold_train_path = PROCESSED / "gold_train"
gold_test_path = PROCESSED / "gold_test"
if not gold_train_path.exists() or not gold_test_path.exists():
    print("Gold belum ada; menyiapkan dari raw CSV ...")
    prepare_gold_from_raw(ensure_raw_csv())

if SMOKE_TEST:
    train = spark.read.parquet(str(gold_train_path)).sample(False, SMOKE_FRACTION, seed=SEED).cache()
    test = spark.read.parquet(str(gold_test_path)).sample(False, SMOKE_FRACTION, seed=SEED).cache()
else:
    train = spark.read.parquet(str(gold_train_path)).cache()
    test = spark.read.parquet(str(gold_test_path)).cache()

train_count = train.count()
test_count = test.count()
train_pos = train.filter(F.col("label") == 1).count()
test_pos = test.filter(F.col("label") == 1).count()
print("Train:", train_count, "| positif:", train_pos, f"({train_pos / max(train_count, 1):.2%})")
print("Test :", test_count, "| positif:", test_pos, f"({test_pos / max(test_count, 1):.2%})")
display(train.groupBy("label").count().orderBy("label"))
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 2. Preprocessing bersama dan bobot kelas

Semua model memakai fitur yang sama (9 numerik + 31 kategorikal). Bobot kelas dihitung dari data latih dengan rumus invers frekuensi: `w_c = n / (2 * n_c)`.""" ))

cells.append(nbf.v4.new_code_cell(r"""from pyspark.ml.feature import OneHotEncoder, StandardScaler, StringIndexer, VectorAssembler

def make_feature_stages():
    indexers = [
        StringIndexer(inputCol=c, outputCol=c + "_idx", handleInvalid="keep")
        for c in categorical_cols
    ]
    encoders = [
        OneHotEncoder(inputCol=c + "_idx", outputCol=c + "_ohe", dropLast=True)
        for c in categorical_cols
    ]
    assembler = VectorAssembler(
        inputCols=numeric_cols + [c + "_ohe" for c in categorical_cols],
        outputCol="features_raw",
        handleInvalid="keep",
    )
    scaler = StandardScaler(
        inputCol="features_raw", outputCol="features", withMean=False, withStd=True
    )
    return indexers + encoders + [assembler, scaler]

def add_class_weight(df):
    counts = {int(r["label"]): int(r["count"]) for r in df.groupBy("label").count().collect()}
    n = sum(counts.values())
    w0 = n / (2.0 * counts[0]) if counts.get(0) else 1.0
    w1 = n / (2.0 * counts[1]) if counts.get(1) else 1.0
    return df.withColumn(
        "class_weight",
        F.when(F.col("label") == 1, F.lit(float(w1))).otherwise(F.lit(float(w0))),
    )

train = add_class_weight(train).cache()
test = add_class_weight(test).cache()
train_count = train.count()
test_count = test.count()
display(
    train.groupBy("label")
    .agg(F.first("class_weight").alias("weight"), F.count("*").alias("n"))
    .orderBy("label")
    .toPandas()
)
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 3. Fungsi evaluasi

Semua metrik dihitung dari prediksi test set. Perhatikan: recall positif adalah metrik utama selain PR-AUC; accuracy tinggi bisa menyesatkan pada data imbalance.""" ))

cells.append(nbf.v4.new_code_cell(r"""from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator

def evaluate_predictions(pred, model_name):
    pred = pred.cache()
    n = pred.count()
    conf = pred.groupBy("label", "prediction").count().collect()
    cm = {(int(r["label"]), int(r["prediction"])): int(r["count"]) for r in conf}
    tn, fp = cm.get((0, 0), 0), cm.get((0, 1), 0)
    fn, tp = cm.get((1, 0), 0), cm.get((1, 1), 0)

    acc = MulticlassClassificationEvaluator(
        labelCol="label", predictionCol="prediction", metricName="accuracy"
    ).evaluate(pred)
    p_w = MulticlassClassificationEvaluator(
        labelCol="label", predictionCol="prediction", metricName="weightedPrecision"
    ).evaluate(pred)
    r_w = MulticlassClassificationEvaluator(
        labelCol="label", predictionCol="prediction", metricName="weightedRecall"
    ).evaluate(pred)
    f1_w = MulticlassClassificationEvaluator(
        labelCol="label", predictionCol="prediction", metricName="f1"
    ).evaluate(pred)
    roc_auc = BinaryClassificationEvaluator(
        labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderROC"
    ).evaluate(pred)
    pr_auc = BinaryClassificationEvaluator(
        labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderPR"
    ).evaluate(pred)

    precision_pos = tp / (tp + fp) if (tp + fp) else 0.0
    recall_pos = tp / (tp + fn) if (tp + fn) else 0.0
    f1_pos = 2 * precision_pos * recall_pos / (precision_pos + recall_pos) if (precision_pos + recall_pos) else 0.0
    precision_neg = tn / (tn + fn) if (tn + fn) else 0.0
    recall_neg = tn / (tn + fp) if (tn + fp) else 0.0
    f1_neg = 2 * precision_neg * recall_neg / (precision_neg + recall_neg) if (precision_neg + recall_neg) else 0.0

    return {
        "model": model_name,
        "test_rows": int(n),
        "accuracy": float(acc),
        "precision_weighted": float(p_w),
        "recall_weighted": float(r_w),
        "f1_weighted": float(f1_w),
        "roc_auc": float(roc_auc),
        "pr_auc": float(pr_auc),
        "precision_positive": float(precision_pos),
        "recall_positive": float(recall_pos),
        "f1_positive": float(f1_pos),
        "precision_negative": float(precision_neg),
        "recall_negative": float(recall_neg),
        "f1_negative": float(f1_neg),
        "specificity": float(tn / (tn + fp)) if (tn + fp) else 0.0,
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 4. Tuning 4 model

Setiap model memakai `TrainValidationSplit` dengan metrik PR-AUC. Pada mode smoke, grid dipersempit menjadi 1 kombinasi agar cepat; pada mode full, grid mengikuti desain.""" ))

cells.append(nbf.v4.new_code_cell(r"""from pyspark.ml import Pipeline
from pyspark.ml.classification import (
    DecisionTreeClassifier, GBTClassifier, LogisticRegression, RandomForestClassifier,
)
from pyspark.ml.tuning import ParamGridBuilder, TrainValidationSplit

def build_model_specs(smoke):
    specs = []

    lr = LogisticRegression(
        featuresCol="features", labelCol="label", weightCol="class_weight",
        maxIter=50, regParam=0.01, elasticNetParam=0.0,
    )
    lr_grid = (
        ParamGridBuilder()
        .addGrid(lr.regParam, [0.01] if smoke else [0.01, 0.1])
        .addGrid(lr.elasticNetParam, [0.0] if smoke else [0.0, 0.5])
        .build()
    )
    specs.append(("LogisticRegression", lr, lr_grid, {"regParam", "elasticNetParam"}))

    dt = DecisionTreeClassifier(
        featuresCol="features", labelCol="label", weightCol="class_weight",
        seed=SEED, maxDepth=5, minInstancesPerNode=20,
    )
    dt_grid = (
        ParamGridBuilder()
        .addGrid(dt.maxDepth, [5] if smoke else [5, 10])
        .addGrid(dt.minInstancesPerNode, [20] if smoke else [5, 20])
        .build()
    )
    specs.append(("DecisionTreeClassifier", dt, dt_grid, {"maxDepth", "minInstancesPerNode"}))

    rf = RandomForestClassifier(
        featuresCol="features", labelCol="label", weightCol="class_weight",
        seed=SEED, numTrees=50, maxDepth=5, minInstancesPerNode=5,
    )
    rf_grid = (
        ParamGridBuilder()
        .addGrid(rf.numTrees, [20] if smoke else [50, 100])
        .addGrid(rf.maxDepth, [5] if smoke else [5, 10])
        .build()
    )
    specs.append(("RandomForestClassifier", rf, rf_grid, {"numTrees", "maxDepth"}))

    gbt = GBTClassifier(
        featuresCol="features", labelCol="label", weightCol="class_weight",
        seed=SEED, maxIter=20, maxDepth=3, stepSize=0.1,
    )
    gbt_grid = (
        ParamGridBuilder()
        .addGrid(gbt.maxIter, [10] if smoke else [20, 50])
        .addGrid(gbt.maxDepth, [3] if smoke else [3, 5])
        .build()
    )
    specs.append(("GBTClassifier", gbt, gbt_grid, {"maxIter", "maxDepth"}))

    return specs

def extract_best_params(best_model, tuned_names):
    out = {}
    for p, v in best_model.stages[-1].extractParamMap().items():
        if p.name not in tuned_names:
            continue
        if isinstance(v, (np.integer,)):
            v = int(v)
        elif isinstance(v, (np.floating,)):
            v = float(v)
        elif isinstance(v, (np.bool_,)):
            v = bool(v)
        out[p.name] = v
    return out

def save_feature_importance(best_model, model_name, suffix):
    if model_name not in {"DecisionTreeClassifier", "RandomForestClassifier", "GBTClassifier"}:
        return
    clf = best_model.stages[-1]
    imp = clf.featureImportances.toArray()
    out = (
        pd.DataFrame({"feature_index": np.arange(len(imp)), "importance": imp})
        .sort_values("importance", ascending=False)
        .head(30)
    )
    out.to_csv(TABLE_DIR / f"uas_feature_importance_{model_name}{suffix}.csv", index=False)

evaluator = BinaryClassificationEvaluator(
    labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderPR"
)

results = []
best_params_all = {}
if RUN_MODELS:
    for model_name, clf, grid, tuned_names in build_model_specs(SMOKE_TEST):
        print(f"=== {model_name} | grid={len(grid)} ===")
        pipeline = Pipeline(stages=make_feature_stages() + [clf])
        tvs = TrainValidationSplit(
            estimator=pipeline,
            estimatorParamMaps=grid,
            evaluator=evaluator,
            trainRatio=0.8,
            seed=SEED,
            parallelism=2,
        )
        t0 = time.perf_counter()
        cv_model = tvs.fit(train)
        tuning_time = time.perf_counter() - t0
        best_model = cv_model.bestModel
        best_params = extract_best_params(best_model, tuned_names)
        best_params_all[model_name] = best_params

        pred = best_model.transform(test)
        metrics = evaluate_predictions(pred, model_name)
        metrics.update({
            "tuning_time_sec": float(tuning_time),
            "n_grid": int(len(grid)),
            "best_params": json.dumps(best_params, ensure_ascii=False, sort_keys=True),
        })
        results.append(metrics)
        print({
            k: round(metrics[k], 4)
            for k in ("accuracy", "roc_auc", "pr_auc", "recall_positive", "f1_positive")
        })
        print("best_params:", best_params)

        save_feature_importance(best_model, model_name, SUFFIX)
        pd.DataFrame(results).to_csv(TABLE_DIR / f"uas_model_results{SUFFIX}.csv", index=False)
        (TABLE_DIR / f"uas_best_params{SUFFIX}.json").write_text(
            json.dumps(best_params_all, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        pred.unpersist()

results_df = pd.DataFrame(results)
if len(results_df):
    display(results_df.sort_values("pr_auc", ascending=False))
else:
    print("RUN_MODELS=False; bagian model dilewati.")
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 5. Grafik perbandingan model

Grafik memakai metrik yang relevan untuk data imbalance: PR-AUC, recall positif, F1 positif, ROC-AUC, accuracy.""" ))

cells.append(nbf.v4.new_code_cell(r"""if len(results_df):
    plot_df = results_df.sort_values("pr_auc", ascending=False).reset_index(drop=True)
    metric_cols = ["pr_auc", "roc_auc", "recall_positive", "f1_positive", "accuracy"]
    labels = ["PR-AUC", "ROC-AUC", "Recall positif", "F1 positif", "Accuracy"]
    x = np.arange(len(plot_df))
    width = 0.15

    fig, ax = plt.subplots(figsize=(9.0, 4.6))
    for i, (col, label) in enumerate(zip(metric_cols, labels)):
        ax.bar(x + (i - 2) * width, plot_df[col], width, label=label)
    ax.set_xticks(x)
    ax.set_xticklabels(plot_df["model"], rotation=15, ha="right")
    ax.set_ylim(0, 1)
    ax.set_ylabel("Skor")
    ax.set_title("Perbandingan Model UAS")
    ax.legend(ncol=5, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.15))
    fig.tight_layout()
    fig.savefig(FIG_DIR / f"uas_model_comparison{SUFFIX}.png", dpi=150)
    plt.close(fig)
    print("Grafik:", FIG_DIR / f"uas_model_comparison{SUFFIX}.png")
else:
    print("Tidak ada hasil model untuk diplot.")
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 6. Skenario pemrosesan A — CSV vs Parquet

Data Gold train yang sama ditulis ke CSV dan Parquet. Ukur 3 run untuk baca + `count()` + `groupBy("label").count()` dan catat ukuran file.""" ))

cells.append(nbf.v4.new_code_cell(r"""cp_rows = []
if RUN_PROCESSING:
    bench_df = train.drop("class_weight") if "class_weight" in train.columns else train
    csv_dir = PROCESSED / f"uas_bench_gold_csv{SUFFIX}"
    parquet_dir = PROCESSED / f"uas_bench_gold_parquet{SUFFIX}"
    bench_df.write.mode("overwrite").option("header", True).csv(str(csv_dir))
    bench_df.write.mode("overwrite").parquet(str(parquet_dir))
    schema = bench_df.schema

    def dir_size_mb(path):
        return sum(f.stat().st_size for f in Path(path).rglob("*") if f.is_file()) / (1024 * 1024)

    def bench_read_agg(fmt, path):
        times = []
        agg = {}
        n = 0
        for _ in range(N_RUNS):
            t0 = time.perf_counter()
            if fmt == "csv":
                df = spark.read.csv(str(path), header=True, schema=schema)
            else:
                df = spark.read.parquet(str(path))
            n = df.count()
            agg = {int(r["label"]): int(r["count"]) for r in df.groupBy("label").count().collect()}
            times.append(time.perf_counter() - t0)
        return times, n, agg

    csv_times, n_csv, _ = bench_read_agg("csv", csv_dir)
    pq_times, n_pq, _ = bench_read_agg("parquet", parquet_dir)
    for fmt, times, n_rows, size_mb in [
        ("csv", csv_times, n_csv, dir_size_mb(csv_dir)),
        ("parquet", pq_times, n_pq, dir_size_mb(parquet_dir)),
    ]:
        cp_rows.append({
            "scenario": "A_csv_vs_parquet",
            "format": fmt,
            "rows": int(n_rows),
            "file_size_mb": float(size_mb),
            "mean_sec": float(np.mean(times)),
            "std_sec": float(np.std(times, ddof=1)) if len(times) > 1 else 0.0,
            "runs_sec": json.dumps([float(v) for v in times]),
        })

cp_df = pd.DataFrame(cp_rows)
if len(cp_df):
    cp_df.to_csv(TABLE_DIR / f"uas_processing_csv_parquet{SUFFIX}.csv", index=False)
    display(cp_df)

    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.6))
    axes[0].bar(cp_df["format"], cp_df["mean_sec"], yerr=cp_df["std_sec"], capsize=4, color=["#4C72B0", "#55A868"])
    axes[0].set_title("Waktu Baca + Aksi")
    axes[0].set_ylabel("Detik")
    axes[1].bar(cp_df["format"], cp_df["file_size_mb"], color=["#4C72B0", "#55A868"])
    axes[1].set_title("Ukuran File")
    axes[1].set_ylabel("MB")
    fig.suptitle("CSV vs Parquet (Gold Train)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / f"uas_processing_csv_parquet{SUFFIX}.png", dpi=150)
    plt.close(fig)
else:
    print("RUN_PROCESSING=False; skenario A dilewati.")
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 7. Skenario pemrosesan B — pandas+scikit-learn vs PySpark+MLlib

Algoritma sama: Logistic Regression. Subset 10/25/50/100%; 3 run; catat waktu konversi, fit, predict, dan total. Perbedaan implementasi (Spark OHE `dropLast=True`, sklearn `ColumnTransformer`) dicatat di pembahasan.""" ))

cells.append(nbf.v4.new_code_cell(r"""ps_rows = []
if RUN_SKLEARN_BENCH and RUN_PROCESSING:
    from sklearn.compose import ColumnTransformer
    from sklearn.linear_model import LogisticRegression as SkLogisticRegression
    from sklearn.pipeline import Pipeline as SkPipeline
    from sklearn.preprocessing import StandardScaler as SkStandardScaler

    def make_sk_pipeline():
        try:
            ohe = SkOneHotEncoder(handle_unknown="ignore", sparse_output=False)
        except (NameError, TypeError):
            ohe = SkOneHotEncoder(handle_unknown="ignore", sparse=False)
        pre = ColumnTransformer(
            [
                ("num", SkStandardScaler(), numeric_cols),
                ("cat", ohe, categorical_cols),
            ],
            remainder="drop",
        )
        clf = SkLogisticRegression(
            max_iter=50,
            C=1.0 / 0.01,
            solver="lbfgs",
            class_weight="balanced",
            random_state=SEED,
        )
        return SkPipeline([("prep", pre), ("clf", clf)])

    from sklearn.preprocessing import OneHotEncoder as SkOneHotEncoder
    feature_cols = ["label", *numeric_cols, *categorical_cols]
    test_pd = test.select(*feature_cols).toPandas()

    def run_spark_lr(sub):
        pipeline = Pipeline(
            stages=make_feature_stages()
            + [
                LogisticRegression(
                    featuresCol="features", labelCol="label", weightCol="class_weight",
                    maxIter=50, regParam=0.01, elasticNetParam=0.0,
                )
            ]
        )
        t0 = time.perf_counter()
        model = pipeline.fit(sub)
        fit_t = time.perf_counter() - t0
        t0 = time.perf_counter()
        pred = model.transform(test)
        _ = pred.count()
        pred_t = time.perf_counter() - t0
        return fit_t, pred_t

    def run_sklearn_lr(pd_sub, pd_test):
        pipe = make_sk_pipeline()
        X_train = pd_sub[numeric_cols + categorical_cols]
        y_train = pd_sub["label"].astype(int).values
        X_test = pd_test[numeric_cols + categorical_cols]
        t0 = time.perf_counter()
        pipe.fit(X_train, y_train)
        fit_t = time.perf_counter() - t0
        t0 = time.perf_counter()
        _ = pipe.predict(X_test)
        pred_t = time.perf_counter() - t0
        return fit_t, pred_t

    for frac in PROC_FRACTIONS:
        sub = train if frac >= 1.0 else train.sample(False, frac, seed=SEED)
        sub = sub.cache()
        n_sub = sub.count()

        t0 = time.perf_counter()
        sub_pd = sub.select(*feature_cols).toPandas()
        convert_t = time.perf_counter() - t0

        spark_fit, spark_pred = [], []
        for _ in range(N_RUNS):
            f, p = run_spark_lr(sub)
            spark_fit.append(f)
            spark_pred.append(p)

        sk_fit, sk_pred = [], []
        for _ in range(N_RUNS):
            f, p = run_sklearn_lr(sub_pd, test_pd)
            sk_fit.append(f)
            sk_pred.append(p)

        spark_total = [f + p for f, p in zip(spark_fit, spark_pred)]
        sk_total = [convert_t + f + p for f, p in zip(sk_fit, sk_pred)]

        ps_rows.append({
            "fraction": float(frac),
            "train_rows": int(n_sub),
            "framework": "pandas+sklearn",
            "algorithm": "LogisticRegression",
            "convert_sec": float(convert_t),
            "fit_mean_sec": float(np.mean(sk_fit)),
            "fit_std_sec": float(np.std(sk_fit, ddof=1)) if len(sk_fit) > 1 else 0.0,
            "predict_mean_sec": float(np.mean(sk_pred)),
            "predict_std_sec": float(np.std(sk_pred, ddof=1)) if len(sk_pred) > 1 else 0.0,
            "total_mean_sec": float(np.mean(sk_total)),
            "total_std_sec": float(np.std(sk_total, ddof=1)) if len(sk_total) > 1 else 0.0,
            "runs_total_sec": json.dumps([float(v) for v in sk_total]),
        })
        ps_rows.append({
            "fraction": float(frac),
            "train_rows": int(n_sub),
            "framework": "PySpark+MLlib",
            "algorithm": "LogisticRegression",
            "convert_sec": 0.0,
            "fit_mean_sec": float(np.mean(spark_fit)),
            "fit_std_sec": float(np.std(spark_fit, ddof=1)) if len(spark_fit) > 1 else 0.0,
            "predict_mean_sec": float(np.mean(spark_pred)),
            "predict_std_sec": float(np.std(spark_pred, ddof=1)) if len(spark_pred) > 1 else 0.0,
            "total_mean_sec": float(np.mean(spark_total)),
            "total_std_sec": float(np.std(spark_total, ddof=1)) if len(spark_total) > 1 else 0.0,
            "runs_total_sec": json.dumps([float(v) for v in spark_total]),
        })
        if frac < 1.0:
            sub.unpersist()

ps_df = pd.DataFrame(ps_rows)
if len(ps_df):
    ps_df.to_csv(TABLE_DIR / f"uas_processing_pandas_spark{SUFFIX}.csv", index=False)
    display(ps_df)

    fig, ax = plt.subplots(figsize=(7.4, 4.0))
    for fw, color in [("pandas+sklearn", "#DD8452"), ("PySpark+MLlib", "#4C72B0")]:
        part = ps_df[ps_df["framework"] == fw].sort_values("fraction")
        ax.errorbar(
            part["fraction"] * 100, part["total_mean_sec"], yerr=part["total_std_sec"],
            marker="o", capsize=4, label=fw, color=color,
        )
    ax.set_xlabel("Persentase data latih (%)")
    ax.set_ylabel("Total waktu (detik)")
    ax.set_title("pandas+scikit-learn vs PySpark+MLlib (Logistic Regression)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / f"uas_processing_pandas_spark{SUFFIX}.png", dpi=150)
    plt.close(fig)
else:
    print("RUN_SKLEARN_BENCH=False; skenario B dilewati.")
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 8. Ringkasan dan ekspor

Ringkasan disimpan ke `reports/artifacts/uas_summary` dengan akhiran `_smoke` saat mode smoke. Di Colab, ZIP hasil akan diunduh otomatis.""" ))

cells.append(nbf.v4.new_code_cell(r"""summary = {
    "smoke_test": SMOKE_TEST,
    "suffix": SUFFIX,
    "environment": {
        "runtime": "Google Colab" if IN_COLAB else "Local",
        "python": platform.python_version(),
        "pyspark": spark.version,
        "platform": platform.platform(),
        "cores": int(os.cpu_count() or 0),
        "spark_master": "local[*]",
        "driver_memory": "4g",
        "shuffle_partitions": 8,
    },
    "data": {
        "train_rows": int(train_count),
        "test_rows": int(test_count),
        "train_positive": int(train_pos) if "train_pos" in globals() else None,
        "test_positive": int(test_pos) if "test_pos" in globals() else None,
        "smoke_fraction": SMOKE_FRACTION if SMOKE_TEST else 1.0,
    },
    "model_results": results_df.to_dict(orient="records") if len(results_df) else [],
    "processing_csv_parquet": cp_df.to_dict(orient="records") if len(cp_df) else [],
    "processing_pandas_spark": ps_df.to_dict(orient="records") if len(ps_df) else [],
    "files": sorted(
        [p.name for p in FIG_DIR.glob(f"uas_*{SUFFIX}*")]
        + [p.name for p in TABLE_DIR.glob(f"uas_*{SUFFIX}*")]
    ),
}
summary_path = ARTIFACT_DIR / f"uas_summary{SUFFIX}.json"
summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
print("Summary:", summary_path)

zip_base = BASE / ("BD2026_UAS_SMOKE_Results" if SMOKE_TEST else "BD2026_UAS_Results")
zip_path = shutil.make_archive(str(zip_base), "zip", root_dir=str(REPORTS))
print("ZIP:", zip_path)

if IN_COLAB:
    from google.colab import files
    files.download(zip_path)

spark.stop()
print("SELESAI")
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 9. Checklist setelah smoke test

- [ ] Semua sel smoke test selesai tanpa error; cek `uas_model_results_smoke.csv`, `uas_processing_*_smoke.csv`.
- [ ] Ubah `SMOKE_TEST=False`; jalankan ulang untuk hasil final (tanpa akhiran `_smoke`).
- [ ] Lengkapi error analysis (contoh FP/FN), pemetaan nama fitur untuk feature importance, dan threshold tuning bila diperlukan.
- [ ] Bandingkan hasil dengan baseline UTS (accuracy 88,62%; ROC-AUC 66,35%; PR-AUC 21,68%; recall positif 1,86%).
- [ ] Tulis Bab IV, perbarui Bab III, lalu siapkan slide 12–18 dan latihan presentasi 15 menit.
- [ ] Jangan mencampur file `_smoke` ke laporan/slide final.""" ))

nb.cells = cells
nbf.write(nb, str(OUT))
print(OUT)
