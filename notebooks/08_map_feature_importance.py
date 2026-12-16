from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
TRAIN = BASE / "dataset" / "processed" / "gold_train"
TABLE_DIR = BASE / "reports" / "tables"

NUMERIC_COLS = [
    "age_numeric", "time_in_hospital", "num_lab_procedures", "num_procedures",
    "num_medications", "number_outpatient", "number_emergency", "number_inpatient",
    "number_diagnoses",
]
CATEGORICAL_COLS = [
    "admission_type_id", "discharge_disposition_id", "admission_source_id",
    "max_glu_serum", "A1Cresult", "metformin", "repaglinide", "nateglinide",
    "chlorpropamide", "glimepiride", "acetohexamide", "glipizide", "glyburide",
    "tolbutamide", "pioglitazone", "rosiglitazone", "acarbose", "miglitol",
    "troglitazone", "tolazamide", "insulin", "glyburide-metformin",
    "glipizide-metformin", "glimepiride-pioglitazone", "metformin-rosiglitazone",
    "metformin-pioglitazone", "change", "diabetesMed",
    "diag_1_group", "diag_2_group", "diag_3_group",
]


def spark_frequency_order(values: pd.Series) -> list[str]:
    counts = values.astype("string").fillna("<null>").value_counts(dropna=False)
    ordered = sorted(counts.items(), key=lambda item: (-int(item[1]), str(item[0])))
    return [str(label) for label, _ in ordered]


def build_mapping() -> pd.DataFrame:
    records = []
    for idx, col in enumerate(NUMERIC_COLS):
        records.append({
            "feature_index": idx,
            "source_column": col,
            "encoded_value": "",
            "feature_type": "numeric",
        })

    categorical_df = pd.read_parquet(TRAIN, columns=CATEGORICAL_COLS)
    next_index = len(NUMERIC_COLS)
    for col in CATEGORICAL_COLS:
        labels = spark_frequency_order(categorical_df[col])
        kept = labels
        for label in kept:
            records.append({
                "feature_index": next_index,
                "source_column": col,
                "encoded_value": label,
                "feature_type": "one_hot",
            })
            next_index += 1
    return pd.DataFrame(records)


def main() -> None:
    mapping = build_mapping()
    mapping.to_csv(TABLE_DIR / "uas_feature_index_mapping.csv", index=False)

    for model in (
        "DecisionTreeClassifier",
        "RandomForestClassifier",
        "GBTClassifier",
    ):
        src = TABLE_DIR / f"uas_feature_importance_{model}.csv"
        dst = TABLE_DIR / f"uas_feature_importance_{model}_named.csv"
        imp = pd.read_csv(src)
        named = imp.merge(mapping, on="feature_index", how="left")
        named["feature_label"] = named.apply(
            lambda row: (
                f"{row['source_column']}={row['encoded_value']}"
                if row["feature_type"] == "one_hot"
                else row["source_column"]
            ),
            axis=1,
        )
        named = named[
            ["feature_index", "feature_label", "source_column", "encoded_value",
             "feature_type", "importance"]
        ]
        named.to_csv(dst, index=False)
        print(f"\n{model}: {len(named)} rows -> {dst.name}")
        print(named.head(12).to_string(index=False))


if __name__ == "__main__":
    main()
