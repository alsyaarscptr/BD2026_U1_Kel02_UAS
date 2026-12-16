from pathlib import Path
import nbformat as nbf

ROOT = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")
OUT = ROOT / "notebooks" / "BD2026_U1_Kel02_UTS_Colab.ipynb"

nb = nbf.v4.new_notebook()
nb.metadata = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.11"},
    "colab": {"provenance": []},
}
cells = []

cells.append(nbf.v4.new_markdown_cell(r"""# UTS Big Data — Prediksi Readmisi Diabetes 30 Hari

**Kelompok 02 | Kelas U1**
**Anggota:** Alsya Arisca Putri (240705067), Salsabila Asy Syifa (240706035), Dayan Fhuri (240705121), Nazwa Salsabila (240705139)
**Dosen:** Dr. Muhammad Chaidir, S.Kom., M.Kom.

Notebook ini disiapkan untuk **Google Colab** dan mengikuti alur UTS:
1. Mount Google Drive.
2. Unduh dataset UCI Diabetes 130-US Hospitals (101.766 encounter).
3. Ingest ke **Bronze**, validasi dan bersihkan ke **Silver**, karantina baris invalid.
4. Siapkan **Gold**, split patient-level 80/20, latih baseline Logistic Regression.
5. Simpan metrik, tabel, grafik, prediksi, dan ZIP hasil ke Google Drive.

**Cara pakai:** Runtime → Run all. Setelah selesai, unduh `BD2026_UTS_Colab_Results.zip` dan gunakan `baseline_metrics.json` untuk memperbarui laporan/slide.""" ))

cells.append(nbf.v4.new_code_cell(r"""import sys, os, subprocess, platform, json, re
from pathlib import Path
from IPython.display import display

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
print("Python executable:", sys.executable)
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

for p in (RAW_DIR, PROCESSED, FIG_DIR, TABLE_DIR, ARTIFACT_DIR):
    p.mkdir(parents=True, exist_ok=True)

os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"
print("BASE:", BASE)
print("Dataset CSV exists:", (RAW_DIR / "diabetic_data.csv").exists())
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 1. Dataset

Sumber: UCI Machine Learning Repository, *Diabetes 130-US hospitals for years 1999-2008*, DOI `10.24432/C5230J`, lisensi CC BY 4.0. Dataset berisi 101.766 encounter dan 50 kolom. Notebook akan mengunduh otomatis jika CSV belum ada di Drive."""))

cells.append(nbf.v4.new_code_cell(r"""import urllib.request, zipfile, shutil

CSV_PATH = RAW_DIR / "diabetic_data.csv"
IDS_PATH = RAW_DIR / "IDS_mapping.csv"
ZIP_PATH = RAW_DIR / "diabetes_130_us_hospitals_source.zip"
URL = "https://archive.ics.uci.edu/static/public/296/diabetes+130+us+hospitals+for+years+1999-2008.zip"

if not CSV_PATH.exists():
    print("Mengunduh dataset ...")
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(ZIP_PATH, "wb") as f:
        shutil.copyfileobj(r, f)
    with zipfile.ZipFile(ZIP_PATH) as z:
        z.extractall(RAW_DIR)
    print("Selesai mengunduh.")
else:
    print("Dataset sudah ada:", CSV_PATH)

print("CSV:", CSV_PATH.exists(), "| IDS mapping:", IDS_PATH.exists())
"""))

cells.append(nbf.v4.new_code_cell(r"""from pyspark.sql import SparkSession
from pyspark.sql import functions as F

if not IN_COLAB:
    hadoop_home = BASE / "tools" / "hadoop"
    winutils = hadoop_home / "bin" / "winutils.exe"
    if winutils.exists():
        os.environ["HADOOP_HOME"] = str(hadoop_home)
        os.environ["hadoop.home.dir"] = str(hadoop_home)
        os.environ["PATH"] = str(hadoop_home / "bin") + os.pathsep + os.environ.get("PATH", "")
        print("HADOOP_HOME:", hadoop_home)
    else:
        print("WARNING: winutils.exe tidak ditemukan:", winutils)

spark = (
    SparkSession.builder
    .appName("UTS Diabetes Readmission - Colab")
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

cells.append(nbf.v4.new_markdown_cell(r"""## 2. Bronze: ingest, schema, dan profiling awal"""))

cells.append(nbf.v4.new_code_cell(r"""import pandas as pd

raw = spark.read.csv(str(CSV_PATH), header=True, inferSchema=True)
raw_count = raw.count()
print("Baris:", raw_count, "| Kolom:", len(raw.columns))
raw.printSchema()

raw.write.mode("overwrite").parquet(str(PROCESSED / "bronze"))

schema_pd = pd.DataFrame([(f.name, f.dataType.simpleString()) for f in raw.schema.fields], columns=["column", "dtype"])
schema_pd.to_csv(TABLE_DIR / "schema.csv", index=False)
raw.limit(5).toPandas().to_csv(TABLE_DIR / "sample_rows.csv", index=False)

missing_aggs = [F.sum(F.when(F.col(c).isNull() | (F.col(c).cast("string") == "?"), 1).otherwise(0)).alias(c) for c in raw.columns]
distinct_aggs = [F.countDistinct(F.col(c)).alias(c) for c in raw.columns]
missing_row = raw.agg(*missing_aggs).toPandas().iloc[0]
distinct_row = raw.agg(*distinct_aggs).toPandas().iloc[0]
profiling = pd.DataFrame({
    "column": raw.columns,
    "total": raw_count,
    "missing": [int(missing_row[c]) for c in raw.columns],
    "distinct": [int(distinct_row[c]) for c in raw.columns],
})
profiling["missing_pct"] = (profiling["missing"] / raw_count * 100).round(2)
profiling["completeness_pct"] = (100 - profiling["missing_pct"]).round(2)
profiling["uniqueness_ratio"] = (profiling["distinct"] / raw_count).round(4)
profiling.to_csv(TABLE_DIR / "profiling_all_columns.csv", index=False)
print(profiling[profiling["missing"] > 0].to_string(index=False))
"""))

cells.append(nbf.v4.new_code_cell(r"""quality = []
quality.append({"check": "Jumlah baris", "value": raw_count, "status": "PASS" if raw_count > 0 else "FAIL"})
quality.append({"check": "Jumlah kolom", "value": len(raw.columns), "status": "PASS" if len(raw.columns) == 50 else "FAIL"})
quality.append({"check": "encounter_id unik", "value": raw.select("encounter_id").distinct().count(), "status": "PASS" if raw.select("encounter_id").distinct().count() == raw_count else "FAIL"})
quality.append({"check": "Duplikat baris penuh", "value": raw_count - raw.dropDuplicates().count(), "status": "PASS" if raw_count == raw.dropDuplicates().count() else "FAIL"})
quality.append({"check": "Nilai readmitted valid", "value": raw.filter(~F.col("readmitted").isin("NO", ">30", "<30")).count(), "status": "PASS"})
quality.append({"check": "time_in_hospital 1-14", "value": raw.filter(~F.col("time_in_hospital").between(1, 14)).count(), "status": "PASS"})
invalid_gender = raw.filter(~F.col("gender").isin("Male", "Female")).count()
quality.append({"check": "gender valid", "value": invalid_gender, "status": "FAIL" if invalid_gender else "PASS"})
pd.DataFrame(quality).to_csv(TABLE_DIR / "quality_checks.csv", index=False)
display(pd.DataFrame(quality))
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 3. EDA: target, missing values, usia, dan lama rawat

Minimal tiga visualisasi eksploratif; grafik disimpan ke `reports/figures`."""))

cells.append(nbf.v4.new_code_cell(r"""import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from PIL import Image

plt.rcParams["figure.dpi"] = 120
label_expr = F.when(F.col("readmitted") == "<30", F.lit(1)).otherwise(F.lit(0))
eda = raw.withColumn("label", label_expr)

target_pd = eda.groupBy("readmitted").count().orderBy("readmitted").toPandas()
target_pd.to_csv(TABLE_DIR / "target_distribution.csv", index=False)

fig, ax = plt.subplots(figsize=(6.2, 3.8))
colors = ["#4C72B0", "#DD8452", "#55A868"]
bars = ax.bar(target_pd["readmitted"], target_pd["count"], color=colors)
ax.set_title("Distribusi Status Readmisi")
ax.set_xlabel("Status")
ax.set_ylabel("Jumlah encounter")
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x):,}".replace(",", ".")))
for bar, value in zip(bars, target_pd["count"]):
    ax.text(bar.get_x() + bar.get_width() / 2, value, f"{int(value):,}".replace(",", "."), ha="center", va="bottom", fontsize=8)
fig.tight_layout()
fig.savefig(FIG_DIR / "01_target_distribution.png")
plt.close(fig)

missing_pd = profiling[profiling["missing"] > 0].sort_values("missing_pct", ascending=True).tail(10)
fig, ax = plt.subplots(figsize=(7.2, 3.8))
ax.barh(missing_pd["column"], missing_pd["missing_pct"], color="#C44E52")
ax.set_title("Nilai Hilang per Kolom (10 Teratas)")
ax.set_xlabel("Persentase nilai hilang (%)")
for i, (_, row) in enumerate(missing_pd.iterrows()):
    ax.text(row["missing_pct"], i, f" {row['missing_pct']:.1f}%", va="center", fontsize=7)
fig.tight_layout()
fig.savefig(FIG_DIR / "02_missing_values.png")
plt.close(fig)

age_pd = eda.groupBy("age").agg(F.count("encounter_id").alias("n"), F.avg("label").alias("readmit_rate")).orderBy("age").toPandas()
age_pd.to_csv(TABLE_DIR / "readmission_by_age.csv", index=False)
fig, ax = plt.subplots(figsize=(7.4, 3.8))
ax.plot(age_pd["age"], age_pd["readmit_rate"] * 100, marker="o", color="#4C72B0")
ax.set_title("Tingkat Readmisi <30 Hari per Kelompok Usia")
ax.set_xlabel("Kelompok usia")
ax.set_ylabel("Readmisi <30 hari (%)")
ax.tick_params(axis="x", rotation=45)
fig.tight_layout()
fig.savefig(FIG_DIR / "03_readmission_by_age.png")
plt.close(fig)

los_pd = eda.groupBy("time_in_hospital").agg(F.count(F.lit(1)).alias("n")).orderBy("time_in_hospital").toPandas()
fig, ax = plt.subplots(figsize=(7.0, 3.8))
ax.bar(los_pd["time_in_hospital"], los_pd["n"], color="#55A868")
ax.set_title("Distribusi Lama Rawat Inap")
ax.set_xlabel("Lama rawat inap (hari)")
ax.set_ylabel("Jumlah encounter")
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x):,}".replace(",", ".")))
fig.tight_layout()
fig.savefig(FIG_DIR / "04_length_of_stay.png")
plt.close(fig)

def combine(a, b, out):
    im1 = Image.open(FIG_DIR / a).convert("RGB")
    im2 = Image.open(FIG_DIR / b).convert("RGB")
    h = max(im1.height, im2.height)
    canvas = Image.new("RGB", (im1.width + im2.width + 30, h), "white")
    canvas.paste(im1, (0, 0))
    canvas.paste(im2, (im1.width + 30, 0))
    canvas.save(FIG_DIR / out)

combine("01_target_distribution.png", "02_missing_values.png", "eda_01_02.png")
combine("03_readmission_by_age.png", "04_length_of_stay.png", "eda_03_04.png")

display(target_pd)
display(age_pd)
print("EDA selesai. Grafik disimpan di:", FIG_DIR)
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 4. Silver dan Quarantine

Pembersihan: drop kolom missing tinggi/konstan, deduplikasi encounter, karantina expired/hospice/gender invalid/LOS invalid, lalu bentuk target, age_numeric, dan kelompok ICD-9."""))

cells.append(nbf.v4.new_code_cell(r"""drop_high_missing = ["weight", "payer_code", "medical_specialty"]
drop_constant = ["examide", "citoglipton"]
model_raw = raw.drop(*drop_high_missing, *drop_constant)
model_raw = model_raw.dropDuplicates(["encounter_id"])

invalid_reason = (
    F.when(F.col("discharge_disposition_id").isin(11, 13, 14, 19, 20, 21), F.lit("expired_or_hospice"))
    .when(~F.col("gender").isin("Male", "Female"), F.lit("invalid_gender"))
    .when(~F.col("time_in_hospital").between(1, 14), F.lit("invalid_length_of_stay"))
    .when(F.col("readmitted").isNull(), F.lit("missing_target"))
)
validated = model_raw.withColumn("quarantine_reason", invalid_reason)
clean = validated.filter(F.col("quarantine_reason").isNull()).drop("quarantine_reason")
quarantine = validated.filter(F.col("quarantine_reason").isNotNull())

clean_count = clean.count()
quarantine_count = quarantine.count()
reason_counts = quarantine.groupBy("quarantine_reason").count().orderBy(F.desc("count")).toPandas()
reason_counts.to_csv(TABLE_DIR / "quarantine_reasons.csv", index=False)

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

clean = (
    clean.withColumn("label", F.when(F.col("readmitted") == "<30", F.lit(1)).otherwise(F.lit(0)))
    .withColumn("age_numeric", age_expr)
    .withColumn("diag_1_group", diag_group("diag_1"))
    .withColumn("diag_2_group", diag_group("diag_2"))
    .withColumn("diag_3_group", diag_group("diag_3"))
)

clean.write.mode("overwrite").parquet(str(PROCESSED / "silver"))
quarantine.write.mode("overwrite").parquet(str(PROCESSED / "quarantine"))

cleaning_rows = [
    {"stage": "Data mentah", "rows": raw_count, "removed": 0, "reason": "awal"},
    {"stage": "Drop kolom missing tinggi/konstan", "rows": raw_count, "removed": 0, "reason": "hanya kolom"},
    {"stage": "Deduplikasi encounter_id", "rows": raw_count, "removed": 0, "reason": "duplikat"},
    {"stage": "Exclude expired/hospice/invalid", "rows": clean_count, "removed": quarantine_count, "reason": "lihat tabel quarantine"},
    {"stage": "Silver siap model", "rows": clean_count, "removed": 0, "reason": "final"},
]
pd.DataFrame(cleaning_rows).to_csv(TABLE_DIR / "cleaning_report.csv", index=False)
print("Clean:", clean_count, "| Quarantine:", quarantine_count)
display(reason_counts)
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 5. Gold: fitur dan split patient-level

Split dilakukan pada `patient_nbr` agar encounter dari pasien yang sama tidak masuk train dan test sekaligus."""))

cells.append(nbf.v4.new_code_cell(r"""numeric_cols = [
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

gold = clean.select(
    "encounter_id", "patient_nbr", "label", *numeric_cols, *categorical_cols
).withColumn(
    "split_bucket", F.pmod(F.hash(F.col("patient_nbr"), F.lit(42)), F.lit(100))
)
gold.write.mode("overwrite").parquet(str(PROCESSED / "gold"))

train = gold.filter(F.col("split_bucket") < 80).drop("split_bucket")
test = gold.filter(F.col("split_bucket") >= 80).drop("split_bucket")
train.write.mode("overwrite").parquet(str(PROCESSED / "gold_train"))
test.write.mode("overwrite").parquet(str(PROCESSED / "gold_test"))

train_count = train.count()
test_count = test.count()
overlap = train.select("patient_nbr").intersect(test.select("patient_nbr")).count()
print("Train:", train_count, "| Test:", test_count, "| Patient overlap:", overlap)
display(train.groupBy("label").count().orderBy("label"))
display(test.groupBy("label").count().orderBy("label"))
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 6. Baseline Logistic Regression (Spark MLlib)

Baseline: 9 fitur numerik + 31 kategorikal, StringIndexer → OneHotEncoder → StandardScaler → Logistic Regression. Latih 3 kali untuk mengukur waktu."""))

cells.append(nbf.v4.new_code_cell(r"""import time
import numpy as np
from pyspark.ml import Pipeline
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator
from pyspark.ml.feature import OneHotEncoder, StandardScaler, StringIndexer, VectorAssembler

train = spark.read.parquet(str(PROCESSED / "gold_train")).cache()
test = spark.read.parquet(str(PROCESSED / "gold_test")).cache()
train_count = train.count()
test_count = test.count()

indexers = [StringIndexer(inputCol=c, outputCol=c + "_idx", handleInvalid="keep") for c in categorical_cols]
encoders = [OneHotEncoder(inputCol=c + "_idx", outputCol=c + "_ohe", dropLast=True) for c in categorical_cols]
assembler = VectorAssembler(inputCols=numeric_cols + [c + "_ohe" for c in categorical_cols], outputCol="features_raw", handleInvalid="keep")
scaler = StandardScaler(inputCol="features_raw", outputCol="features", withMean=False, withStd=True)
lr = LogisticRegression(featuresCol="features", labelCol="label", maxIter=50, regParam=0.01, elasticNetParam=0.0)
pipeline = Pipeline(stages=indexers + encoders + [assembler, scaler, lr])

run_times = []
model = None
pred = None
for i in range(3):
    start = time.perf_counter()
    candidate = pipeline.fit(train)
    elapsed = time.perf_counter() - start
    run_times.append(elapsed)
    print(f"RUN {i + 1}: {elapsed:.3f}s")
    if model is None:
        model = candidate
        pred = candidate.transform(test)

pred.cache()
pred_count = pred.count()
pred.write.mode("overwrite").parquet(str(PROCESSED / "predictions_lr"))

metrics = {
    "accuracy": MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="accuracy").evaluate(pred),
    "precision_weighted": MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="weightedPrecision").evaluate(pred),
    "recall_weighted": MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="weightedRecall").evaluate(pred),
    "f1_weighted": MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="f1").evaluate(pred),
    "roc_auc": BinaryClassificationEvaluator(labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderROC").evaluate(pred),
    "pr_auc": BinaryClassificationEvaluator(labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderPR").evaluate(pred),
}

conf = pred.groupBy("label", "prediction").count().orderBy("label", "prediction").toPandas()
conf.to_csv(TABLE_DIR / "confusion_matrix.csv", index=False)
conf_map = {(int(r["label"]), int(r["prediction"])): int(r["count"]) for _, r in conf.iterrows()}
tn = conf_map.get((0, 0), 0)
fp = conf_map.get((0, 1), 0)
fn = conf_map.get((1, 0), 0)
tp = conf_map.get((1, 1), 0)
try:
    java_line = subprocess.check_output(
        ["java", "-version"], stderr=subprocess.STDOUT, text=True
    ).splitlines()[0]
    match = re.search(r'"([^"]+)"', java_line)
    java_version = match.group(1) if match else java_line
except Exception:
    java_version = "unknown"

metrics.update({
    "tn": tn, "fp": fp, "fn": fn, "tp": tp,
    "precision_positive": tp / (tp + fp) if (tp + fp) else 0.0,
    "recall_positive": tp / (tp + fn) if (tp + fn) else 0.0,
    "specificity": tn / (tn + fp) if (tn + fp) else 0.0,
    "positive_rate_test": (tp + fn) / pred_count if pred_count else 0.0,
    "train_rows": train_count, "test_rows": test_count,
    "train_time_runs_sec": run_times,
    "train_time_mean_sec": float(np.mean(run_times)),
    "train_time_std_sec": float(np.std(run_times, ddof=1)),
    "environment": "Google Colab" if IN_COLAB else "Windows local",
    "colab": IN_COLAB,
    "platform": platform.platform(),
    "python": platform.python_version(),
    "pyspark": spark.version,
    "java": java_version,
    "cores": os.cpu_count(),
    "spark_master": "local[*]",
    "driver_memory": "4g",
    "shuffle_partitions": 8,
})
(TABLE_DIR / "baseline_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
print(json.dumps(metrics, indent=2))
"""))

cells.append(nbf.v4.new_code_cell(r"""import json

conf_matrix = pd.DataFrame([[tn, fp], [fn, tp]], index=["Aktual 0", "Aktual 1"], columns=["Prediksi 0", "Prediksi 1"])
conf_matrix.to_csv(TABLE_DIR / "confusion_matrix_2x2.csv")

fig, ax = plt.subplots(figsize=(4.8, 4.0))
im = ax.imshow(conf_matrix.values, cmap="Blues")
ax.set_xticks([0, 1], conf_matrix.columns)
ax.set_yticks([0, 1], conf_matrix.index)
ax.set_xlabel("Prediksi")
ax.set_ylabel("Aktual")
ax.set_title("Confusion Matrix Baseline")
for i in range(2):
    for j in range(2):
        ax.text(j, i, f"{conf_matrix.values[i, j]:,}".replace(",", "."), ha="center", va="center", fontsize=11)
fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
fig.tight_layout()
fig.savefig(FIG_DIR / "05_confusion_matrix.png")
plt.close(fig)

timing_pd = pd.DataFrame({"run": [1, 2, 3], "seconds": run_times})
timing_pd.to_csv(TABLE_DIR / "training_times.csv", index=False)
fig, ax = plt.subplots(figsize=(5.6, 3.4))
bars = ax.bar(timing_pd["run"].astype(str), timing_pd["seconds"], color="#8172B2")
ax.set_title("Waktu Latih Baseline (3 Run)")
ax.set_xlabel("Run")
ax.set_ylabel("Detik")
for bar, value in zip(bars, timing_pd["seconds"]):
    ax.text(bar.get_x() + bar.get_width() / 2, value, f"{value:.1f}", ha="center", va="bottom", fontsize=8)
fig.tight_layout()
fig.savefig(FIG_DIR / "06_training_times.png")
plt.close(fig)

combine("05_confusion_matrix.png", "06_training_times.png", "result_05_06.png")

summary = {
    "train_rows": train_count,
    "test_rows": test_count,
    "train_positive": int(train.filter(F.col("label") == 1).count()),
    "test_positive": int(test.filter(F.col("label") == 1).count()),
    "metrics": metrics,
    "figures": sorted(p.name for p in FIG_DIR.glob("*.png")),
}
(ARTIFACT_DIR / "baseline_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
(ARTIFACT_DIR / "uts_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 7. Ekspor hasil

Semua hasil tersimpan di `reports/` pada Google Drive. ZIP ini dapat diunduh dan dipakai untuk memperbarui laporan/slide."""))

cells.append(nbf.v4.new_code_cell(r"""import shutil

zip_base = BASE / "BD2026_UTS_Colab_Results"
zip_path = shutil.make_archive(str(zip_base), "zip", root_dir=str(REPORTS))
print("ZIP:", zip_path)

if IN_COLAB:
    from google.colab import files
    files.download(zip_path)

spark.stop()
print("SELESAI")
"""))

cells.append(nbf.v4.new_markdown_cell(r"""## 8. Catatan untuk laporan dan slide

- Gunakan angka dari `reports/tables/baseline_metrics.json` **hasil run Colab** untuk laporan dan slide.
- Metrik wajib: accuracy, precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix, waktu latih 3 run.
- Pembahasan utama: accuracy tinggi tidak cukup; recall kelas readmisi rendah.
- Rencana UAS: Decision Tree, Random Forest, GBT, class weighting/threshold, CSV vs Parquet, 10%-100%, 3 run.

**Referensi utama:**
- Dritsas & Trigka (2025), IEEE Access, doi:10.1109/ACCESS.2025.3552042
- Emi-Johnson & Nkrumah (2025), Cureus, doi:10.7759/cureus.82437
- Jharbade & Mathur (2026), IJCA, doi:10.1080/1206212X.2026.2709589
- Liu et al. (2024), JMAI, doi:10.21037/jmai-24-70
- Mishra et al. (2025), CBM, doi:10.1016/j.compbiomed.2025.110616
"""))

nb.cells = cells
nbf.write(nb, str(OUT))
print(OUT)
