from pathlib import Path
import json
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")

from pyspark.ml import Pipeline
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator
from pyspark.ml.feature import OneHotEncoder, StandardScaler, StringIndexer, VectorAssembler
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

ROOT = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")
HADOOP_HOME = ROOT / "tools" / "hadoop"
os.environ["HADOOP_HOME"] = str(HADOOP_HOME)
os.environ["PATH"] = str(HADOOP_HOME / "bin") + os.pathsep + os.environ.get("PATH", "")

PROCESSED = ROOT / "dataset" / "processed"
FIG_DIR = ROOT / "reports" / "figures"
TABLE_DIR = ROOT / "reports" / "tables"
ARTIFACT_DIR = ROOT / "reports" / "artifacts"
for path in (FIG_DIR, TABLE_DIR, ARTIFACT_DIR):
    path.mkdir(parents=True, exist_ok=True)

spark = (
    SparkSession.builder
    .appName("UTS Baseline Diabetes Readmission")
    .master("local[8]")
    .config("spark.driver.memory", "4g")
    .config("spark.sql.shuffle.partitions", "8")
    .config("spark.ui.enabled", "false")
    .config("spark.hadoop.hadoop.home.dir", str(HADOOP_HOME))
    .getOrCreate()
)
spark.sparkContext.setLogLevel("ERROR")

train = spark.read.parquet(str(PROCESSED / "gold_train")).cache()
test = spark.read.parquet(str(PROCESSED / "gold_test")).cache()
train_count = train.count()
test_count = test.count()
print("train", train_count, "test", test_count)
print("train label", [r.asDict() for r in train.groupBy("label").count().collect()])
print("test label", [r.asDict() for r in test.groupBy("label").count().collect()])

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
    inputCol="features_raw",
    outputCol="features",
    withMean=False,
    withStd=True,
)
lr = LogisticRegression(
    featuresCol="features",
    labelCol="label",
    maxIter=50,
    regParam=0.01,
    elasticNetParam=0.0,
)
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

summary = {
    "train_rows": train_count,
    "test_rows": test_count,
    "train_positive": int(train.filter(F.col("label") == 1).count()),
    "test_positive": int(test.filter(F.col("label") == 1).count()),
    "metrics": metrics,
    "figures": sorted(p.name for p in FIG_DIR.glob("*.png")),
}
(ARTIFACT_DIR / "baseline_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
print("DONE")
spark.stop()
