from pathlib import Path
import json

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")
FIG = ROOT / "reports" / "figures"
TABLES = ROOT / "reports" / "tables"
OUT = ROOT / "reports" / "BD2026_U1_Kel02_UAS_Slide.pptx"

M = json.loads((TABLES / "baseline_metrics.json").read_text(encoding="utf-8"))


def pct(key, digits=2):
    return f"{M[key] * 100:.{digits}f}".replace(".", ",")


def pct_value(value, digits=2):
    return f"{value * 100:.{digits}f}".replace(".", ",")


def num(key):
    return f"{M[key]:,}".replace(",", ".")


def fmt_int(value):
    return f"{value:,}".replace(",", ".")


def fmt_sec(value):
    return f"{value:.2f}".replace(".", ",")


F1_POS = 2 * M["precision_positive"] * M["recall_positive"] / (M["precision_positive"] + M["recall_positive"])
TRIVIAL_ACC = 1 - M["positive_rate_test"]
PR_RATIO = f"{M['pr_auc'] / M['positive_rate_test']:.1f}".replace(".", ",")
ENVIRONMENT = M.get("environment", "Local")
PYTHON_VERSION = M.get("python", "3.x")
PYSPARK_VERSION = M.get("pyspark", "4.x")
JAVA_VERSION = M.get("java", "17+")
if '"' in JAVA_VERSION:
    JAVA_VERSION = JAVA_VERSION.split('"')[1]
JAVA_VERSION = JAVA_VERSION.replace("java version ", "").strip()
CORES = M.get("cores", "n/a")
SPARK_MASTER = M.get("spark_master", "local[*]")

NAVY = RGBColor(0x0B, 0x1F, 0x3A)
NAVY2 = RGBColor(0x14, 0x2E, 0x52)
TEAL = RGBColor(0x0F, 0x8B, 0x8D)
TEAL_LIGHT = RGBColor(0xE5, 0xF4, 0xF4)
ORANGE = RGBColor(0xD9, 0x6B, 0x4F)
RED = RGBColor(0xB8, 0x3A, 0x3A)
GRAY = RGBColor(0x55, 0x5F, 0x6D)
LIGHT = RGBColor(0xF4, 0xF7, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MID = RGBColor(0xD8, 0xE2, 0xEA)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def add_rect(slide, x, y, w, h, fill, line=None, radius=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(0.8)
    return shape


def add_text(slide, text, x, y, w, h, size=18, bold=False, color=NAVY, align=PP_ALIGN.LEFT, font="Segoe UI", anchor=MSO_ANCHOR.TOP, italic=False, line_spacing=1.0, margins=(0.02, 0.02, 0.02, 0.02)):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margins[0])
    tf.margin_right = Inches(margins[1])
    tf.margin_top = Inches(margins[2])
    tf.margin_bottom = Inches(margins[3])
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return box


def add_paragraphs(slide, items, x, y, w, h, size=16, color=NAVY, bullet=False, gap=7, font="Segoe UI", line_spacing=1.05):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = line_spacing
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = ("-  " if bullet else "") + item
        run.font.name = font
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return box


def add_slide(title, kicker):
    slide = prs.slides.add_slide(BLANK)
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = WHITE
    add_rect(slide, 0, 0, 13.333, 0.16, NAVY, radius=False)
    add_rect(slide, 0.55, 0.42, 0.08, 0.62, TEAL, radius=False)
    add_text(slide, kicker.upper(), 0.78, 0.35, 8.8, 0.25, size=10, bold=True, color=TEAL)
    add_text(slide, title, 0.78, 0.60, 11.8, 0.55, size=26, bold=True, color=NAVY)
    add_text(slide, "UAS Big Data | Kelompok 02", 0.55, 7.14, 6.0, 0.2, size=8.5, color=GRAY)
    add_text(slide, str(len(prs.slides)), 12.45, 7.12, 0.4, 0.2, size=9, color=GRAY, align=PP_ALIGN.RIGHT)
    return slide


def add_picture_fit(slide, filename, x, y, max_w, max_h):
    from PIL import Image
    path = FIG / filename
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    left = x + (max_w - w) / 2
    top = y + (max_h - h) / 2
    pic = slide.shapes.add_picture(str(path), Inches(left), Inches(top), Inches(w), Inches(h))
    return pic


def add_kpi(slide, label, value, note, x, y, w, h, color=NAVY):
    add_rect(slide, x, y, w, h, LIGHT, line=MID)
    add_text(slide, label, x + 0.15, y + 0.12, w - 0.3, 0.25, size=9.5, bold=True, color=GRAY)
    add_text(slide, value, x + 0.15, y + 0.40, w - 0.3, 0.5, size=26, bold=True, color=color)
    add_text(slide, note, x + 0.15, y + h - 0.34, w - 0.3, 0.25, size=8.5, color=GRAY)


def add_footer_note(slide, text):
    add_text(slide, text, 0.55, 6.83, 11.9, 0.2, size=8, italic=True, color=GRAY)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text



UAS = json.loads((ROOT / "reports" / "artifacts" / "uas_summary.json").read_text(encoding="utf-8"))
MODELS = {row["model"]: row for row in UAS["model_results"]}
MODEL_LABEL = {
    "LogisticRegression": "Logistic Regression",
    "DecisionTreeClassifier": "Decision Tree",
    "RandomForestClassifier": "Random Forest",
    "GBTClassifier": "Gradient-Boosted Trees",
}
CP = {row["format"]: row for row in UAS["processing_csv_parquet"]}
PS = UAS["processing_pandas_spark"]
LR = MODELS["LogisticRegression"]
DT = MODELS["DecisionTreeClassifier"]
RF = MODELS["RandomForestClassifier"]
GBT = MODELS["GBTClassifier"]


def pv(value, digits=2):
    return f"{value * 100:.{digits}f}".replace(".", ",")


def sec(value, digits=2):
    return f"{value:.{digits}f}".replace(".", ",")


def add_table(slide, headers, rows, x, y, w, h, col_w=None, font_size=9.2):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    if col_w:
        for i, width in enumerate(col_w):
            table.columns[i].width = Inches(width)
    for r in range(len(rows) + 1):
        for c in range(len(headers)):
            cell = table.cell(r, c)
            cell.text = str(headers[c] if r == 0 else rows[r - 1][c])
            cell.margin_left = Inches(0.04)
            cell.margin_right = Inches(0.04)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else (LIGHT if r % 2 == 0 else WHITE)
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for run in p.runs:
                    run.font.name = "Segoe UI"
                    run.font.size = Pt(font_size)
                    run.font.bold = r == 0
                    run.font.color.rgb = WHITE if r == 0 else NAVY
    return table


# 1 Cover
s = prs.slides.add_slide(BLANK)
bg = s.background.fill
bg.solid()
bg.fore_color.rgb = NAVY
add_rect(s, 0, 0, 0.22, 7.5, TEAL, radius=False)
add_text(s, "UAS BIG DATA  |  2026", 0.85, 0.55, 6.0, 0.3, size=12, bold=True, color=RGBColor(0x8F, 0xD4, 0xD4))
add_text(s, "Perbandingan Empat Model dan Dua Skenario Pemrosesan untuk Prediksi Readmisi Diabetes 30 Hari", 0.85, 1.15, 11.5, 1.7, size=33, bold=True, color=WHITE, line_spacing=1.05)
add_text(s, "Logistic Regression, Decision Tree, Random Forest, Gradient-Boosted Trees | PySpark MLlib", 0.85, 3.0, 11.5, 0.5, size=15, color=RGBColor(0xC9, 0xD6, 0xE2))
add_rect(s, 0.85, 3.75, 5.6, 0.02, TEAL, radius=False)
add_text(s, "Disusun oleh:", 0.85, 4.0, 3.0, 0.25, size=11, bold=True, color=WHITE)
members = ["Alsya Arisca Putri  |  240705067", "Salsabila Asy Syifa  |  240706035", "Dayan Fhuri  |  240705121", "Nazwa Salsabila  |  240705139"]
add_paragraphs(s, members, 0.85, 4.32, 6.0, 1.2, size=11, color=RGBColor(0xD8, 0xE2, 0xEA), gap=4)
add_text(s, "Kelompok 02  |  Kelas U1\nDosen Pengampu: Dr. Muhammad Chaidir, S.Kom., M.Kom.\n16 Desember 2026", 8.2, 4.15, 4.2, 1.0, size=11, color=RGBColor(0xD8, 0xE2, 0xEA))
add_text(s, "Dataset: Diabetes 130-US Hospitals  |  101.766 encounter  |  CC BY 4.0", 0.85, 6.72, 11.6, 0.3, size=9, color=RGBColor(0x8F, 0xA9, 0xC2))
notes(s, "Perkenalkan tujuan UAS: membandingkan empat model dan dua skenario pemrosesan secara adil.")

# 2 Context
s = add_slide("Latar belakang & tujuan UAS", "Konteks")
add_paragraphs(s, [
    "Readmisi 30 hari adalah indikator mutu layanan dan sumber biaya; pasien diabetes berisiko tinggi.",
    "Kelas readmisi <30 hari hanya 11,2% dari seluruh encounter.",
    "Baseline UTS: accuracy 88,62% tetapi recall positif hanya 1,86%.",
    "Pertanyaan UAS: apakah model lebih kompleks dan class weighting memperbaiki deteksi readmisi?",
    "Tujuan: membandingkan 4 model, mengukur trade-off kelas, dan mengevaluasi 2 skenario pemrosesan.",
], 0.85, 1.55, 6.1, 4.3, size=15.5, bullet=True, gap=11)
add_kpi(s, "ENCOUNTER", "101.766", "dataset awal, 50 kolom", 7.2, 1.5, 5.3, 1.35)
add_kpi(s, "PREVALENSI POSITIF", "11,2%", "readmisi <30 hari", 7.2, 3.0, 5.3, 1.35, color=ORANGE)
add_kpi(s, "RECALL BASELINE", "1,86%", "42 dari 2.262 readmisi", 7.2, 4.5, 5.3, 1.35, color=RED)
add_footer_note(s, "Baseline tinggi secara accuracy tetapi hampir tidak mendeteksi readmisi; UAS menguji perbaikan yang terukur.")
notes(s, "Tekankan kontras accuracy vs recall dan rumusan masalah UAS.")

# 3 Data & pipeline
s = add_slide("Dari 101.766 encounter ke Gold yang siap model", "Data & pipeline")
add_paragraphs(s, [
    "101.766 encounter, 50 kolom, 18,3 MB, CC BY 4.0.",
    "Pembersihan: 2.426 baris dikarantina (expired/hospice/invalid).",
    "99.340 baris siap model -> 79.455 train / 19.885 test.",
    "Positif train 9.052 (11,39%); test 2.262 (11,38%).",
    "9 numerik + 31 kategorikal; 160 dimensi setelah one-hot.",
    "Split patient-level 80/20, seed 42, mencegah kebocoran antar-encounter.",
], 0.85, 1.55, 5.9, 4.3, size=14.5, bullet=True, gap=9)
add_rect(s, 7.0, 1.45, 5.55, 4.8, LIGHT, line=MID)
add_picture_fit(s, "pipeline_diagram.png", 7.2, 1.65, 5.15, 4.4)
add_footer_note(s, "Bronze-Silver-Gold-Quarantine memisahkan data mentah, bersih, siap model, dan baris yang dikarantina.")
notes(s, "Jelaskan pipeline dan angka split; ini fondasi perbandingan yang adil.")

# 4 Models
s = add_slide("Empat model dibandingkan pada fitur dan split yang sama", "Metode")
cards = [
    ("LR", "Logistic Regression", "regParam 0,01-0,1\nelasticNet 0-0,5"),
    ("DT", "Decision Tree", "maxDepth 5-10\nminInstances 5-20"),
    ("RF", "Random Forest", "numTrees 50-100\nmaxDepth 5-10"),
    ("GBT", "Gradient-Boosted Trees", "maxIter 20-50\nmaxDepth 3-5"),
]
for i, (abbr, name, body) in enumerate(cards):
    x = 0.75 + i * 3.12
    add_rect(s, x, 1.5, 2.75, 2.15, LIGHT if i < 3 else TEAL_LIGHT, line=MID)
    add_text(s, abbr, x + 0.18, 1.68, 0.8, 0.45, size=26, bold=True, color=TEAL)
    add_text(s, name, x + 0.18, 2.17, 2.4, 0.35, size=11.5, bold=True, color=NAVY)
    add_text(s, body, x + 0.18, 2.62, 2.4, 0.65, size=10.5, color=GRAY, line_spacing=1.05)
add_paragraphs(s, [
    "Class weighting: bobot invers frekuensi kelas pada data latih.",
    "Tuning: ParamGridBuilder + TrainValidationSplit 80/20, seed 42, parallelism 2.",
    "Metrik tuning: PR-AUC; test set hanya dievaluasi sekali per model.",
    "Metrik laporan: accuracy, ROC-AUC, PR-AUC, precision/recall/F1 positif, specificity, waktu tuning.",
], 0.85, 3.95, 11.9, 2.3, size=14, bullet=True, gap=8)
add_footer_note(s, "Setiap model menguji 4 kombinasi hyperparameter; tidak ada test leakage.")
notes(s, "Jelaskan mengapa PR-AUC dan recall positif menjadi metrik utama.")

# 5 Environment
s = add_slide("Evaluasi metrik kelas minoritas di lingkungan terbatas", "Evaluasi")
add_paragraphs(s, [
    "Accuracy saja menyesatkan ketika kelas positif minoritas.",
    "Metrik utama: PR-AUC dan recall positif.",
    "Metrik pendukung: F1 positif, precision positif, specificity, ROC-AUC, confusion matrix.",
    "Waktu tuning dilaporkan; benchmark pemrosesan diulang 3 kali.",
    "Test set 19.885 baris (2.262 positif) dipakai sekali di akhir.",
], 0.85, 1.55, 6.1, 4.0, size=15, bullet=True, gap=11)
add_rect(s, 7.2, 1.45, 5.3, 4.9, NAVY)
add_text(s, "Lingkungan eksperimen", 7.5, 1.7, 4.7, 0.3, size=11, bold=True, color=RGBColor(0x8F, 0xD4, 0xD4))
env_rows = [
    ("Runtime", "Google Colab"),
    ("Python", "3.13.18"),
    ("PySpark", "4.0.0"),
    ("Java", "17.0.21.1"),
    ("CPU / RAM", "2 vCPU / 12,67 GB"),
    ("Spark", "local[*], driver 4 GB"),
    ("Shuffle", "8 partisi"),
]
y = 2.15
for k, v in env_rows:
    add_text(s, k, 7.5, y, 1.5, 0.3, size=10, color=RGBColor(0x8F, 0xA9, 0xC2))
    add_text(s, v, 9.0, y - 0.02, 3.2, 0.3, size=11, bold=True, color=WHITE)
    y += 0.55
add_footer_note(s, "Lingkungan dicatat karena jumlah core, memori, dan partisi memengaruhi waktu pemrosesan.")
notes(s, "Sebutkan konfigurasi teknis dan alasan metrik kelas minoritas.")

# 6 Results table + figure
s = add_slide("GBT unggul tipis di PR-AUC; LR unggul di accuracy", "Hasil model")
rows = [
    (MODEL_LABEL[name], pv(MODELS[name]["accuracy"]), pv(MODELS[name]["roc_auc"]),
     pv(MODELS[name]["pr_auc"]), pv(MODELS[name]["recall_positive"]), pv(MODELS[name]["f1_positive"]),
     sec(MODELS[name]["tuning_time_sec"], 1))
    for name in ["GBTClassifier", "LogisticRegression", "RandomForestClassifier", "DecisionTreeClassifier"]
]
add_table(s, ["Model", "Acc", "ROC-AUC", "PR-AUC", "Recall+", "F1+", "Tuning (s)"], rows,
          0.65, 1.45, 7.7, 2.35, col_w=[2.05, 0.95, 1.05, 1.0, 0.9, 0.85, 0.9], font_size=9.0)
add_paragraphs(s, [
    "PR-AUC: GBT 21,78% > LR 21,56% > RF 20,49% > DT 13,18%.",
    "Selisih GBT-LR hanya 0,21 poin persentase (praktis setara).",
    "LR unggul accuracy 67,39% dan ROC-AUC 66,37%.",
    "Tuning: LR 82,4 dtk; DT 85,6; GBT 174,2; RF 187,1.",
    "Tidak ada model dominan di semua metrik.",
], 0.75, 4.0, 7.2, 2.3, size=13, bullet=True, gap=8)
add_picture_fit(s, "uas_model_comparison.png", 8.55, 1.45, 4.25, 4.9)
add_footer_note(s, "Sumber: uas_model_results.csv; test 19.885 baris; angka final, bukan smoke test.")
notes(s, "Bandingkan PR-AUC primer dan accuracy pendukung; jangan mengklaim dominasi dari selisih tipis.")

# 7 Error analysis
s = add_slide("Recall naik besar, tetapi false positive melonjak", "Analisis kesalahan")
rows = [
    ("Baseline LR", fmt_int(M["tp"]), fmt_int(M["fp"]), fmt_int(M["fn"]), pv(M["precision_positive"]), pv(M["recall_positive"]), pv(M["specificity"])),
    ("LR (UAS)", fmt_int(LR["tp"]), fmt_int(LR["fp"]), fmt_int(LR["fn"]), pv(LR["precision_positive"]), pv(LR["recall_positive"]), pv(LR["specificity"])),
    ("RF (UAS)", fmt_int(RF["tp"]), fmt_int(RF["fp"]), fmt_int(RF["fn"]), pv(RF["precision_positive"]), pv(RF["recall_positive"]), pv(RF["specificity"])),
    ("GBT (UAS)", fmt_int(GBT["tp"]), fmt_int(GBT["fp"]), fmt_int(GBT["fn"]), pv(GBT["precision_positive"]), pv(GBT["recall_positive"]), pv(GBT["specificity"])),
    ("DT (UAS)", fmt_int(DT["tp"]), fmt_int(DT["fp"]), fmt_int(DT["fn"]), pv(DT["precision_positive"]), pv(DT["recall_positive"]), pv(DT["specificity"])),
]
add_table(s, ["Model", "TP", "FP", "FN", "Precision+", "Recall+", "Specificity"], rows,
          0.65, 1.45, 7.8, 2.75, col_w=[1.55, 0.85, 0.95, 0.95, 1.2, 1.05, 1.25], font_size=8.8)
add_paragraphs(s, [
    "Baseline: 42 TP, 43 FP; specificity 99,76%.",
    "Class weighting: 1.224-1.351 TP, tetapi FP 5.447-7.093.",
    "Recall : 1,86% -> 54,11-59,73%.",
    "Precision turun dari 49,41% menjadi 16,00-18,35%.",
    "DT recall tertinggi, tetapi PR-AUC terendah (13,18%).",
], 0.75, 4.5, 7.4, 2.1, size=13, bullet=True, gap=7)
add_kpi(s, "LR: TP", "1.224", "dari 2.262 readmisi", 8.7, 1.45, 4.0, 1.3, color=TEAL)
add_kpi(s, "LR: FP", "5.447", "naik dari 43", 8.7, 2.95, 4.0, 1.3, color=RED)
add_kpi(s, "PR-AUC vs baseline", "21,56%", "baseline 21,68%", 8.7, 4.45, 4.0, 1.3, color=ORANGE)
add_footer_note(s, "Bobot kelas mengubah trade-off keputusan, belum memperbaiki kualitas ranking risiko.")
notes(s, "Tekankan biaya false positive dan mengapa recall tinggi tidak otomatis lebih baik.")

# 8 Feature importance
s = add_slide("Riwayat rawat inap paling menentukan pada GBT", "Feature importance")
add_rect(s, 0.55, 1.42, 7.0, 4.85, WHITE, line=MID)
add_picture_fit(s, "uas_feature_importance_GBT.png", 0.72, 1.58, 6.65, 4.5)
add_paragraphs(s, [
    "number_inpatient (10,16%) adalah fitur terkuat.",
    "Lalu: num_lab_procedures, num_medications, time_in_hospital, age_numeric.",
    "Discharge disposition dan diagnosis groups juga berkontribusi.",
    "Importance = kontribusi model, bukan hubungan kausal.",
    "Pemetaan indeks one-hot ke nama fitur wajib dilakukan sebelum interpretasi.",
], 7.85, 1.55, 4.75, 4.3, size=13, bullet=True, gap=9)
add_footer_note(s, "Sumber: uas_feature_importance_GBTClassifier_named.csv; fitur kategorikal dipetakan kembali ke nama aslinya.")
notes(s, "Tekankan interpretasi fitur tidak boleh melampaui sifat prediktif model.")

# 9 Processing A
s = add_slide("Parquet lebih kecil dan lebih cepat daripada CSV", "Benchmark A")
add_rect(s, 0.55, 1.42, 7.0, 4.85, WHITE, line=MID)
add_picture_fit(s, "uas_processing_csv_parquet.png", 0.72, 1.58, 6.65, 4.5)
add_kpi(s, "UKURAN FILE", "9,1x", "Parquet lebih kecil", 7.9, 1.45, 4.75, 1.35, color=TEAL)
add_kpi(s, "WAKTU BACA", "4,2x", "Parquet lebih cepat", 7.9, 2.95, 4.75, 1.35, color=TEAL)
add_paragraphs(s, [
    "CSV: 12,24 MB; 1,250 ± 0,391 detik.",
    "Parquet: 1,35 MB; 0,300 ± 0,037 detik.",
    "Tiga run per format; operasi baca + count + groupBy(label).",
    "Parquet juga lebih stabil (std dev lebih kecil).",
], 7.95, 4.5, 4.65, 1.9, size=11.5, bullet=True, gap=5)
add_footer_note(s, "Data train 79.455 baris; skenario A mengukur ukuran dan waktu baca berulang.")
notes(s, "Jelaskan mengapa Parquet cocok untuk data antara pipeline.")

# 10 Processing B
s = add_slide("pandas unggul pada skala 79 ribu baris dan 2 vCPU", "Benchmark B")
add_rect(s, 0.55, 1.42, 7.0, 4.85, WHITE, line=MID)
add_picture_fit(s, "uas_processing_pandas_spark.png", 0.72, 1.58, 6.65, 4.5)
add_kpi(s, "100% DATA", "2,7x", "pandas lebih cepat", 7.9, 1.45, 4.75, 1.3, color=TEAL)
add_kpi(s, "10% DATA", "8,2x", "Spark lebih lambat", 7.9, 2.9, 4.75, 1.3, color=ORANGE)
add_paragraphs(s, [
    "100%: pandas 5,766 ± 0,108 dtk vs Spark 15,530 ± 0,710 dtk.",
    "10%: pandas 1,004 dtk vs Spark 8,213 dtk.",
    "Overhead JVM/scheduling besar di data kecil.",
    "Selisih mengecil seiring skala; klaster multi-node dapat mengubah kesimpulan.",
], 7.95, 4.35, 4.65, 2.05, size=11, bullet=True, gap=5)
add_footer_note(s, "Logistic Regression yang sama, subset 10/25/50/100%, 3 run; waktu total mean ± std.")
notes(s, "Jangan generalisasi berlebihan: hasil ini spesifik untuk skala dan 2 vCPU.")

# 11 Discussion
s = add_slide("Pembahasan: trade-off, bukan satu model untuk semua", "Diskusi")
discussion = [
    ("MODEL", "GBT unggul tipis di PR-AUC; LR unggul accuracy/ROC-AUC. Perbedaan 0,21 pp belum cukup untuk klaim dominasi."),
    ("KELAS", "Class weighting menaikkan recall 1,86% -> 54-60%, tetapi false positive naik dari 43 menjadi 5.447-7.093."),
    ("PEMROSESAN", "Parquet unggul untuk data antara; pandas lebih cepat di skala kecil; Spark berpotensi unggul di skala besar."),
]
for i, (head, body) in enumerate(discussion):
    x = 0.75 + i * 4.15
    add_rect(s, x, 1.55, 3.85, 4.25, LIGHT if i != 1 else TEAL_LIGHT, line=MID)
    add_text(s, head, x + 0.22, 1.8, 3.4, 0.35, size=12, bold=True, color=TEAL)
    add_text(s, body, x + 0.22, 2.35, 3.4, 2.9, size=14, color=NAVY, line_spacing=1.1)
add_rect(s, 0.75, 6.05, 11.85, 0.62, NAVY)
add_text(s, "Pilihan model klinis harus mempertimbangkan biaya false negative versus false positive.", 0.95, 6.18, 11.45, 0.3, size=12.5, bold=True, color=WHITE)
add_footer_note(s, "PR-AUC hampir sama dengan baseline menunjukkan ranking risiko belum membaik signifikan.")
notes(s, "Diskusikan implikasi klinis dari trade-off recall, precision, dan specificity.")

# 12 Limitations
s = add_slide("Limitasi dan rekomendasi pengembangan", "Ke depan")
add_paragraphs(s, [
    "Satu kali evaluasi test set; belum ada uji signifikansi atau validasi silang berulang.",
    "Threshold tetap 0,5; kalibrasi probabilitas dan threshold tuning belum dilakukan.",
    "Ruang tuning dibatasi 4 kombinasi per model karena batas waktu.",
    "Dataset 1999-2008 dari satu sistem rumah sakit; validitas eksternal terbatas.",
    "Eksperimen pada 2 vCPU, bukan klaster Spark multi-node.",
], 0.85, 1.55, 5.85, 4.4, size=14, bullet=True, gap=10)
add_rect(s, 6.95, 1.45, 5.55, 4.8, TEAL_LIGHT, line=MID)
add_text(s, "Rekomendasi", 7.2, 1.72, 4.9, 0.3, size=12, bold=True, color=TEAL)
add_paragraphs(s, [
    "Threshold tuning dan kalibrasi probabilitas.",
    "Validasi silang berulang / bootstrap untuk selisih model.",
    "Feature engineering dan seleksi fitur yang lebih kaya.",
    "Benchmark Spark pada data lebih besar dan klaster multi-node.",
    "Validasi eksternal atau temporal.",
], 7.2, 2.2, 4.95, 3.6, size=13, bullet=True, gap=10)
add_footer_note(s, "Hasil ini adalah bukti awal yang jujur, bukan klaim model terbaik secara mutlak.")
notes(s, "Sampaikan limitasi secara terbuka dan kaitkan dengan rekomendasi.")

# 13 Conclusion
s = add_slide("Kesimpulan", "Penutup")
add_paragraphs(s, [
    "Pipeline PySpark dan split patient-level 80/20 berhasil dijalankan pada 99.340 baris siap model.",
    "Empat model selesai dan dievaluasi sekali pada test set 19.885 baris.",
    "GBT PR-AUC tertinggi (21,78%); LR accuracy (67,39%) dan ROC-AUC (66,37%) tertinggi.",
    "Class weighting menaikkan recall positif dari 1,86% ke 54,11-59,73%, dengan false positive meningkat.",
    "Parquet 9,1x lebih kecil dan 4,2x lebih cepat; pandas 2,7x lebih cepat dari Spark pada 100% data.",
    "Tidak ada model dominan; pemilihan model dan alat bergantung pada tujuan klinis dan skala data.",
], 0.85, 1.55, 11.8, 4.3, size=15, bullet=True, gap=10)
add_rect(s, 0.85, 5.95, 11.8, 0.62, TEAL_LIGHT, line=MID)
add_text(s, "Kontribusi: evaluasi jujur 4 model, error analysis, feature importance, dan benchmark 2 skenario pemrosesan.", 1.05, 6.08, 11.4, 0.3, size=12, bold=True, color=NAVY)
add_footer_note(s, "Semua anggota kelompok berkontribusi dan siap menjelaskan bagian masing-masing.")
notes(s, "Akhiri dengan tiga pesan utama: metrik kelas minoritas, trade-off, dan bukti pemrosesan.")

# 14 References
s = add_slide("Referensi & terima kasih", "Penutup")
refs = [
    "Dritsas & Trigka (2025). Applying machine learning on big data with Apache Spark. IEEE Access, 13, 53377-53393. doi:10.1109/ACCESS.2025.3552042",
    "Emi-Johnson & Nkrumah (2025). Predicting 30-day hospital readmission ... Cureus. doi:10.7759/cureus.82437",
    "Jharbade & Mathur (2026). Class imbalance in diabetic readmission prediction ... IJCA, 48(8), 637-651. doi:10.1080/1206212X.2026.2709589",
    "Liu, Sue, & Wu (2024). Comparison of machine learning models ... JMAI, 7, 23. doi:10.21037/jmai-24-70",
    "Mishra, Tanniru, & Sreedharan (2025). Prediction of 30-day readmission ... CBM, 195, 110616. doi:10.1016/j.compbiomed.2025.110616",
    "UCI Machine Learning Repository (2014). Diabetes 130-US hospitals for years 1999-2008. doi:10.24432/C5230J",
]
add_paragraphs(s, refs, 0.85, 1.5, 11.7, 4.2, size=11.5, color=GRAY, bullet=True, gap=9)
add_text(s, "Terima kasih.", 0.85, 5.85, 5.0, 0.55, size=32, bold=True, color=NAVY)
add_text(s, "Repositori: github.com/alsyaarscptr/BD2026_U1_Kel02_UAS", 0.85, 6.42, 11.7, 0.3, size=10, color=TEAL)
add_footer_note(s, "Kelompok 02 | Kelas U1 | UAS Big Data 2026")
notes(s, "Ucapkan terima kasih dan buka sesi tanya jawab.")

prs.save(OUT)
print(OUT)
