from pathlib import Path
import json
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")

from pyspark.ml import Pipeline
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator
from pyspark.ml.feature import Imputer, OneHotEncoder, StandardScaler, StringIndexer, VectorAssembler
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

ROOT = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")
HADOOP_HOME = ROOT / "tools" / "hadoop"
os.environ["HADOOP_HOME"] = str(HADOOP_HOME)
os.environ["PATH"] = str(HADOOP_HOME / "bin") + os.pathsep + os.environ.get("PATH", "")
RAW_CSV = ROOT / "dataset" / "raw" / "diabetic_data.csv"
PROCESSED = ROOT / "dataset" / "processed"
FIG_DIR = ROOT / "reports" / "figures"
TABLE_DIR = ROOT / "reports" / "tables"
ARTIFACT_DIR = ROOT / "reports" / "artifacts"
for path in (PROCESSED, FIG_DIR, TABLE_DIR, ARTIFACT_DIR):
    path.mkdir(parents=True, exist_ok=True)

plt.rcParams["figure.dpi"] = 150
plt.rcParams["savefig.dpi"] = 150
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.25
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

spark = (
    SparkSession.builder
    .appName("UTS Big Data - Diabetes Readmission")
    .master("local[4]")
    .config("spark.driver.memory", "4g")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.ui.enabled", "false")
    .config("spark.sql.parquet.compression.codec", "snappy")
    .config("spark.hadoop.hadoop.home.dir", str(HADOOP_HOME))
    .getOrCreate()
)
spark.sparkContext.setLogLevel("ERROR")

print("Spark", spark.version)
raw = spark.read.csv(str(RAW_CSV), header=True, inferSchema=True, mode="PERMISSIVE")
raw.cache()
raw_count = raw.count()
print("Raw rows:", raw_count, "columns:", len(raw.columns))

bronze_path = PROCESSED / "bronze"
raw.write.mode("overwrite").parquet(str(bronze_path))
print("Bronze written:", bronze_path)

pd.DataFrame(raw.dtypes, columns=["column", "dtype"]).to_csv(TABLE_DIR / "schema.csv", index=False)
raw.limit(5).toPandas().to_csv(TABLE_DIR / "sample_rows.csv", index=False)

string_cols = [c for c, t in raw.dtypes if t == "string"]
for c in string_cols:
    raw = raw.withColumn(c, F.when(F.col(c) == "?", F.lit(None)).otherwise(F.col(c)))

profile_rows = []
for c in raw.columns:
    agg = raw.agg(
        F.count(F.lit(1)).alias("total"),
        F.sum(F.when(F.col(c).isNull(), F.lit(1)).otherwise(F.lit(0))).alias("missing"),
        F.countDistinct(F.col(c)).alias("distinct"),
    ).first()
    total = int(agg["total"])
    missing = int(agg["missing"] or 0)
    distinct = int(agg["distinct"] or 0)
    profile_rows.append({
        "column": c,
        "total": total,
        "missing": missing,
        "missing_pct": round(100 * missing / total, 2) if total else 0,
        "distinct": distinct,
        "completeness_pct": round(100 * (total - missing) / total, 2) if total else 0,
        "uniqueness_ratio": round(distinct / total, 4) if total else 0,
    })
profiling = pd.DataFrame(profile_rows).sort_values(["missing_pct", "column"], ascending=[False, True])
profiling.to_csv(TABLE_DIR / "profiling_all_columns.csv", index=False)

quality_checks = []
def add_check(name, value, passed):
    quality_checks.append({"check": name, "value": str(value), "status": "PASS" if passed else "FAIL"})

add_check("Jumlah baris", raw_count, raw_count > 0)
add_check("Jumlah kolom", len(raw.columns), len(raw.columns) > 0)
add_check("encounter_id unik", raw.select("encounter_id").distinct().count(), raw.select("encounter_id").distinct().count() == raw_count)
add_check("Duplikat baris penuh", raw_count - raw.dropDuplicates().count(), raw_count == raw.dropDuplicates().count())
add_check("Nilai readmitted valid", raw.filter(~F.col("readmitted").isin("NO", ">30", "<30")).count(), raw.filter(~F.col("readmitted").isin("NO", ">30", "<30")).count() == 0)
add_check("time_in_hospital 1-14", raw.filter(~F.col("time_in_hospital").between(1, 14)).count(), raw.filter(~F.col("time_in_hospital").between(1, 14)).count() == 0)
add_check("gender valid", raw.filter(~F.col("gender").isin("Male", "Female")).count(), raw.filter(~F.col("gender").isin("Male", "Female")).count() == 0)
pd.DataFrame(quality_checks).to_csv(TABLE_DIR / "quality_checks.csv", index=False)

label_expr = F.when(F.col("readmitted") == "<30", F.lit(1)).otherwise(F.lit(0))
eda = raw.withColumn("label", label_expr)
target_pd = eda.groupBy("readmitted").count().orderBy("readmitted").toPandas()
target_pd.to_csv(TABLE_DIR / "target_distribution.csv", index=False)

fig, ax = plt.subplots(figsize=(6.2, 3.8))
colors = ["#4C72B0", "#DD8452", "#55A868"]
bars = ax.bar(target_pd["readmitted"], target_pd["count"], color=colors)
ax.set_title("Distribusi Status Readmisi")
ax.set_xlabel("Status readmisi")
ax.set_ylabel("Jumlah encounter")
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x):,}".replace(",", ".")))
for bar, value in zip(bars, target_pd["count"]):
    ax.text(bar.get_x() + bar.get_width() / 2, value, f"{value:,}".replace(",", "."), ha="center", va="bottom", fontsize=8)
fig.tight_layout()
fig.savefig(FIG_DIR / "01_target_distribution.png")
plt.close(fig)

missing_pd = profiling.head(10).sort_values("missing_pct")
fig, ax = plt.subplots(figsize=(7.2, 4.0))
bars = ax.barh(missing_pd["column"], missing_pd["missing_pct"], color="#C44E52")
ax.set_title("Nilai Hilang per Kolom (10 Teratas)")
ax.set_xlabel("Persentase nilai hilang (%)")
ax.set_ylabel("Kolom")
ax.set_xlim(0, 105)
for bar, value in zip(bars, missing_pd["missing_pct"]):
    ax.text(value + 1, bar.get_y() + bar.get_height() / 2, f"{value:.1f}%", va="center", fontsize=8)
fig.tight_layout()
fig.savefig(FIG_DIR / "02_missing_values.png")
plt.close(fig)

age_readmit = (
    eda.groupBy("age")
    .agg(F.count(F.lit(1)).alias("n"), F.avg("label").alias("readmit_rate"))
    .orderBy("age")
    .toPandas()
)
age_readmit.to_csv(TABLE_DIR / "readmission_by_age.csv", index=False)
fig, ax = plt.subplots(figsize=(8.0, 3.8))
ax.plot(age_readmit["age"], 100 * age_readmit["readmit_rate"], marker="o", color="#4C72B0")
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

drop_high_missing = ["weight", "payer_code", "medical_specialty"]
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

cleaning_rows = [
    {"stage": "Data mentah", "rows": raw_count, "removed": 0, "reason": "awal"},
    {"stage": "Drop kolom missing tinggi/konstan", "rows": model_raw.count(), "removed": 0, "reason": "hanya kolom"},
    {"stage": "Deduplikasi encounter_id", "rows": model_raw.count(), "removed": raw_count - model_raw.count(), "reason": "duplikat"},
    {"stage": "Exclude expired/hospice/invalid", "rows": clean_count, "removed": quarantine_count, "reason": "lihat tabel quarantine"},
    {"stage": "Silver siap model", "rows": clean_count, "removed": 0, "reason": "final"},
]
cleaning_report = pd.DataFrame(cleaning_rows)
cleaning_report.to_csv(TABLE_DIR / "cleaning_report.csv", index=False)
reason_counts.to_csv(TABLE_DIR / "quarantine_reasons.csv", index=False)

silver_path = PROCESSED / "silver"
clean.write.mode("overwrite").parquet(str(silver_path))
quarantine_path = PROCESSED / "quarantine"
quarantine.write.mode("overwrite").parquet(str(quarantine_path))
print("Silver:", clean_count, "Quarantine:", quarantine_count)

age_map = (
    F.when(F.col("age") == "[0-10)", 5)
    .when(F.col("age") == "[10-20)", 15)
    .when(F.col("age") == "[20-30)", 25)
    .when(F.col("age") == "[30-40)", 35)
    .when(F.col("age") == "[40-50)", 45)
    .when(F.col("age") == "[50-60)", 55)
    .when(F.col("age") == "[60-70)", 65)
    .when(F.col("age") == "[70-80)", 75)
    .when(F.col("age") == "[80-90)", 85)
    .when(F.col("age") == "[90-100)", 95)
    .otherwise(None)
)

def diag_group(column_name):
    raw_code = F.regexp_extract(F.col(column_name), r"^(\d{1,3})", 1)
    code = F.when(raw_code == "", F.lit(None)).otherwise(raw_code).cast("int")
    return (
        F.when(F.col(column_name).isNull(), "Unknown")
        .when(code == 250, "Diabetes")
        .when(code.between(1, 139), "Infectious")
        .when(code.between(140, 239), "Neoplasm")
        .when(code.between(240, 249), "Endocrine")
        .when(code.between(251, 279), "Endocrine")
        .when(code.between(280, 289), "Blood")
        .when(code.between(290, 319), "Mental")
        .when(code.between(320, 389), "Nervous")
        .when(code.between(390, 459), "Circulatory")
        .when(code.between(460, 519), "Respiratory")
        .when(code.between(520, 579), "Digestive")
        .when(code.between(580, 629), "Genitourinary")
        .when(code.between(630, 679), "Pregnancy")
        .when(code.between(680, 709), "Skin")
        .when(code.between(710, 739), "Musculoskeletal")
        .when(code.between(740, 759), "Congenital")
        .when(code.between(760, 779), "Perinatal")
        .when(code.between(780, 799), "Symptoms")
        .when(code.between(800, 999), "Injury")
        .when(F.col(column_name).rlike(r"^[VE]"), "Other")
        .otherwise("Other")
    )

gold_base = (
    clean
    .withColumn("label", label_expr)
    .withColumn("age_numeric", age_map)
    .withColumn("diag_1_group", diag_group("diag_1"))
    .withColumn("diag_2_group", diag_group("diag_2"))
    .withColumn("diag_3_group", diag_group("diag_3"))
)

numeric_cols = [
    "age_numeric",
    "time_in_hospital",
    "num_lab_procedures",
    "num_procedures",
    "num_medications",
    "number_outpatient",
    "number_emergency",
    "number_inpatient",
    "number_diagnoses",
]
categorical_cols = [
    "admission_type_id",
    "discharge_disposition_id",
    "admission_source_id",
    "max_glu_serum",
    "A1Cresult",
    "metformin",
    "repaglinide",
    "nateglinide",
    "chlorpropamide",
    "glimepiride",
    "acetohexamide",
    "glipizide",
    "glyburide",
    "tolbutamide",
    "pioglitazone",
    "rosiglitazone",
    "acarbose",
    "miglitol",
    "troglitazone",
    "tolazamide",
    "insulin",
    "glyburide-metformin",
    "glipizide-metformin",
    "glimepiride-pioglitazone",
    "metformin-rosiglitazone",
    "metformin-pioglitazone",
    "change",
    "diabetesMed",
    "diag_1_group",
    "diag_2_group",
    "diag_3_group",
]
for c in categorical_cols:
    gold_base = gold_base.withColumn(c, F.coalesce(F.col(c).cast("string"), F.lit("Unknown")))
for c in numeric_cols:
    gold_base = gold_base.withColumn(c, F.col(c).cast("double"))

gold = gold_base.select(
    ["patient_nbr", "label", "age", "readmitted"] + numeric_cols + categorical_cols
)
gold = gold.withColumn(
    "patient_bucket",
    F.pmod(F.hash(F.col("patient_nbr"), F.lit(42)), F.lit(100)),
)
train = gold.filter(F.col("patient_bucket") < 80).drop("patient_bucket").cache()
test = gold.filter(F.col("patient_bucket") >= 80).drop("patient_bucket").cache()
train_count = train.count()
test_count = test.count()
print("Train/Test:", train_count, test_count)
print("Train label:", train.groupBy("label").count().collect())
print("Test label:", test.groupBy("label").count().collect())

gold_path = PROCESSED / "gold"
gold.write.mode("overwrite").parquet(str(gold_path))
train.write.mode("overwrite").parquet(str(PROCESSED / "gold_train"))
test.write.mode("overwrite").parquet(str(PROCESSED / "gold_test"))

imputer = Imputer(
    inputCols=numeric_cols,
    outputCols=[c + "_imp" for c in numeric_cols],
    strategy="median",
)
indexers = [
    StringIndexer(inputCol=c, outputCol=c + "_idx", handleInvalid="keep")
    for c in categorical_cols
]
encoders = [
    OneHotEncoder(inputCol=c + "_idx", outputCol=c + "_ohe", dropLast=True)
    for c in categorical_cols
]
assembler = VectorAssembler(
    inputCols=[c + "_imp" for c in numeric_cols] + [c + "_ohe" for c in categorical_cols],
    outputCol="features_raw",
    handleInvalid="keep",
)
scaler = StandardScaler(
    inputCol="features_raw",
    outputCol="features",
    withMean=False,
    withStd=True,
)
lr = LogisticRegression(
    featuresCol="features",
    labelCol="label",
    maxIter=100,
    regParam=0.01,
    elasticNetParam=0.0,
)
pipeline = Pipeline(stages=[imputer] + indexers + encoders + [assembler, scaler, lr])

run_times = []
model = None
pred = None
for i in range(3):
    start = time.perf_counter()
    candidate = pipeline.fit(train)
    elapsed = time.perf_counter() - start
    run_times.append(elapsed)
    if model is None:
        model = candidate
        pred = candidate.transform(test)
    print(f"Run {i + 1}: {elapsed:.3f} s")

pred.cache()
pred_count = pred.count()
pred.write.mode("overwrite").parquet(str(PROCESSED / "predictions_lr"))

metrics = {}
metrics["accuracy"] = MulticlassClassificationEvaluator(
    labelCol="label", predictionCol="prediction", metricName="accuracy"
).evaluate(pred)
metrics["precision_weighted"] = MulticlassClassificationEvaluator(
    labelCol="label", predictionCol="prediction", metricName="weightedPrecision"
).evaluate(pred)
metrics["recall_weighted"] = MulticlassClassificationEvaluator(
    labelCol="label", predictionCol="prediction", metricName="weightedRecall"
).evaluate(pred)
metrics["f1_weighted"] = MulticlassClassificationEvaluator(
    labelCol="label", predictionCol="prediction", metricName="f1"
).evaluate(pred)
metrics["roc_auc"] = BinaryClassificationEvaluator(
    labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderROC"
).evaluate(pred)
metrics["pr_auc"] = BinaryClassificationEvaluator(
    labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderPR"
).evaluate(pred)
conf = pred.groupBy("label", "prediction").count().orderBy("label", "prediction").toPandas()
conf.to_csv(TABLE_DIR / "confusion_matrix.csv", index=False)
conf_map = {(int(r["label"]), int(r["prediction"])): int(r["count"]) for _, r in conf.iterrows()}
tn = conf_map.get((0, 0), 0)
fp = conf_map.get((0, 1), 0)
fn = conf_map.get((1, 0), 0)
tp = conf_map.get((1, 1), 0)
metrics.update({
    "tn": tn,
    "fp": fp,
    "fn": fn,
    "tp": tp,
    "precision_positive": tp / (tp + fp) if (tp + fp) else 0.0,
    "recall_positive": tp / (tp + fn) if (tp + fn) else 0.0,
    "specificity": tn / (tn + fp) if (tn + fp) else 0.0,
    "positive_rate_test": (tp + fn) / pred_count if pred_count else 0.0,
    "train_rows": train_count,
    "test_rows": test_count,
    "raw_rows": raw_count,
    "silver_rows": clean_count,
    "quarantine_rows": quarantine_count,
    "train_time_runs_sec": run_times,
    "train_time_mean_sec": float(np.mean(run_times)),
    "train_time_std_sec": float(np.std(run_times, ddof=1)),
})
(TABLE_DIR / "baseline_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

conf_matrix = pd.DataFrame(
    [[tn, fp], [fn, tp]],
    index=["Aktual 0", "Aktual 1"],
    columns=["Prediksi 0", "Prediksi 1"],
)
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

timing_pd = pd.DataFrame({
    "run": [1, 2, 3],
    "seconds": run_times,
})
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

summary = {
    "raw_rows": raw_count,
    "raw_columns": len(raw.columns),
    "silver_rows": clean_count,
    "quarantine_rows": quarantine_count,
    "train_rows": train_count,
    "test_rows": test_count,
    "train_positive": int(train.filter(F.col("label") == 1).count()),
    "test_positive": int(test.filter(F.col("label") == 1).count()),
    "metrics": metrics,
    "figures": sorted(p.name for p in FIG_DIR.glob("*.png")),
}
(ARTIFACT_DIR / "uts_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
print("DONE")
spark.stop()



