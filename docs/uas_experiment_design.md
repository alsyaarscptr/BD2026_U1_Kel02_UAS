# Desain Eksperimen UAS — Perbandingan Model dan Skenario Pemrosesan

**Kelompok 02 | Kelas U1 | Big Data**
Dataset: Diabetes 130-US Hospitals for Years 1999–2008 (UCI, 101.766 encounter; 50 kolom)

## 1. Tujuan
Membandingkan beberapa algoritma klasifikasi dan skenario pemrosesan secara adil untuk memprediksi readmisi `<30` hari, lalu memilih model dan skenario yang paling menjanjikan berdasarkan bukti, bukan accuracy semata.

## 2. Data dan protokol evaluasi
- Memakai **Gold** hasil pipeline UTS dengan split patient-level: train **79.455** (9.052 positif; 11,39%), test **19.885** (2.262 positif; 11,37%).
- **Test set hanya dipakai sekali** untuk evaluasi akhir. Tuning hanya di dalam train.
- Baseline UTS (Logistic Regression tanpa bobot): accuracy 88,62%; ROC-AUC 66,35%; PR-AUC 21,68%; recall positif 1,86%; F1 positif 3,58%.
- Semua model memakai fitur dan preprocessing yang sama: 9 numerik + 31 kategorikal, `StringIndexer` → `OneHotEncoder` → `VectorAssembler` → `StandardScaler`.
- Penanganan imbalance: `weightCol` dengan bobot invers frekuensi kelas pada data latih.
- Tuning: `ParamGridBuilder` + `TrainValidationSplit` (80/20, seed 42, parallelism 2); metrik tuning **PR-AUC**. Test set tidak disentuh saat tuning.

## 3. Matriks perbandingan model
| Model | Kelas Spark MLlib | Ruang tuning | Parameter tetap |
|---|---|---|---|
| Logistic Regression | `LogisticRegression` | `regParam` [0.01, 0.1]; `elasticNetParam` [0.0, 0.5] | `maxIter=50`, `weightCol` |
| Decision Tree | `DecisionTreeClassifier` | `maxDepth` [5, 10]; `minInstancesPerNode` [5, 20] | `seed=42`, `weightCol` |
| Random Forest | `RandomForestClassifier` | `numTrees` [50, 100]; `maxDepth` [5, 10] | `minInstancesPerNode=5`, `seed=42`, `weightCol` |
| Gradient-Boosted Trees | `GBTClassifier` | `maxIter` [20, 50]; `maxDepth` [3, 5] | `stepSize=0.1`, `seed=42`, `weightCol` |

Minimal 4 algoritma (ketentuan kelompok 4 orang). Opsional bila waktu cukup: tambah 1 algoritma (mis. `LinearSVC`) atau threshold tuning pada model terbaik; jangan menambah tanpa protokol yang adil.

## 4. Metrik yang dilaporkan
- Confusion matrix (TN, FP, FN, TP) dan accuracy.
- Precision, recall, F1 **weighted** serta **per kelas** (positif dan negatif); specificity.
- ROC-AUC dan PR-AUC; waktu tuning/latih (mean ± std untuk 3 run bila memungkinkan).
- Hyperparameter terbaik per model.
- Analisis error (contoh FP/FN), feature importance untuk model tree, dan pembahasan trade-off.
- Model utama dipilih berdasarkan **PR-AUC dan recall positif**, dengan accuracy sebagai pelengkap.

## 5. Perbandingan pemrosesan (minimal 2 skenario)
### Skenario A — CSV vs Parquet
- Data yang sama (Gold train) ditulis ke CSV dan Parquet.
- Ukur 3 run: waktu baca + `count()` + `groupBy("label").count()`; catat ukuran file.
- Bandingkan mean ± std dan jelaskan trade-off ukuran vs kecepatan.

### Skenario B — pandas + scikit-learn vs PySpark + MLlib
- Algoritma sama: **Logistic Regression**; hyperparameter sama (`regParam=0.01`, L2, `maxIter=50`, bobot kelas seimbang).
- Subset data latih: **10%, 25%, 50%, 100%**; test set sama.
- 3 run per subset; catat waktu konversi (untuk pandas), fit, predict, dan total; mean ± std.
- Catat lingkungan: Colab, Python, PySpark, Java, core, RAM, `spark.sql.shuffle.partitions=8`.
- Jelaskan perbedaan implementasi yang wajar (Spark OHE `dropLast=True`, sklearn `ColumnTransformer`; `C=1/regParam`).

## 6. Output yang disimpan
- `reports/tables/uas_model_results.csv` — metrik + hyperparameter terbaik per model.
- `reports/tables/uas_best_params.json` — ringkasan hyperparameter terbaik.
- `reports/tables/uas_processing_csv_parquet.csv` — hasil skenario A.
- `reports/tables/uas_processing_pandas_spark.csv` — hasil skenario B.
- `reports/tables/uas_feature_importance_<model>.csv` — importance (indeks fitur; pemetaan nama menyusul).
- `reports/figures/uas_model_comparison.png` — grafik perbandingan model.
- `reports/figures/uas_processing_csv_parquet.png` — grafik skenario A.
- `reports/figures/uas_processing_pandas_spark.png` — grafik skenario B.
- `reports/artifacts/uas_summary.json` — ringkasan environment, data, model, dan pemrosesan.

## 7. Gate smoke test → full run
- `SMOKE_TEST=True` (default): 1% data, grid 1 kombinasi per model, subset 10%/25%; **hanya untuk validasi kode**. Semua output memakai akhiran `_smoke` agar tidak menimpa hasil final.
- Setelah smoke test lolos: ubah `SMOKE_TEST=False`, jalankan ulang notebook; hasil final memakai nama tanpa `_smoke`.
- Jangan melaporkan angka smoke test di laporan/slide.

## 8. Guardrail
- Tidak boleh ada kebocoran test set ke tuning atau pemilihan model.
- Jangan memilih model hanya dari accuracy; laporkan PR-AUC, recall positif, dan F1 positif.
- Jangan menulis CSV/Parquet atau menjalankan benchmark di dalam folder hasil final tanpa akhiran yang jelas.
- Jika dataset UCI 404, gunakan CSV yang sudah ada di Drive/`dataset/raw` (fallback), jangan mengulang unduhan tanpa batas.
- Hindari `collect()` pada data besar; cache selektif dan `unpersist()` setelah selesai.
- Catat semua versi environment dan seed.

## 9. Pemetaan ke rubrik UAS
| Komponen | Bobot | Bukti yang disiapkan |
|---|---:|---|
| Revisi Bab I–II | 5% | Tujuan, gap, tabel kontribusi |
| Pipeline Bab III | 20% | Diagram, skema, desain eksperimen ini |
| Kualitas kode | 15% | Notebook runnable, seed, output, repo |
| Perbandingan model | 15% | Tabel + grafik + hyperparameter |
| Perbandingan pemrosesan | 15% | Skenario A + B, mean ± std |
| Pembahasan/analisis | 15% | Error analysis, trade-off, kaitan literatur |
| Kesimpulan | 5% | Jawaban pertanyaan penelitian |
| Presentasi/Q&A | 10% | Slide 12–18, latihan 15 menit |
