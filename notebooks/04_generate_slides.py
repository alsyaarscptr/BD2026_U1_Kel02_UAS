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
OUT = ROOT / "reports" / "BD2026_U1_Kel02_UTS_Slide.pptx"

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
    add_text(slide, "UTS Big Data | Kelompok 02", 0.55, 7.14, 6.0, 0.2, size=8.5, color=GRAY)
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


# 1 Title
s = prs.slides.add_slide(BLANK)
bg = s.background.fill
bg.solid()
bg.fore_color.rgb = NAVY
add_rect(s, 0, 0, 0.22, 7.5, TEAL, radius=False)
add_text(s, "UTS BIG DATA  |  2026", 0.85, 0.55, 6.0, 0.3, size=12, bold=True, color=RGBColor(0x8F, 0xD4, 0xD4))
add_text(s, "Prediksi Readmisi Pasien Diabetes\ndalam 30 Hari dengan PySpark MLlib", 0.85, 1.25, 11.2, 1.45, size=36, bold=True, color=WHITE, line_spacing=1.05)
add_text(s, "Baseline Logistic Regression dan Pipeline Bronze-Silver-Gold-Quarantine", 0.85, 2.95, 10.5, 0.5, size=16, color=RGBColor(0xC9, 0xD6, 0xE2))
add_rect(s, 0.85, 3.75, 5.6, 0.02, TEAL, radius=False)
add_text(s, "Disusun oleh:", 0.85, 4.0, 3.0, 0.25, size=11, bold=True, color=WHITE)
members = ["Alsya Arisca Putri  |  240705067", "Salsabila Asy Syifa  |  240706035", "Dayan Fhuri  |  240705121", "Nazwa Salsabila  |  240705139"]
add_paragraphs(s, members, 0.85, 4.32, 6.0, 1.2, size=11, color=RGBColor(0xD8, 0xE2, 0xEA), gap=4)
add_text(s, "Kelompok 02  |  Kelas U1\nDosen Pengampu: Dr. Muhammad Chaidir, S.Kom., M.Kom.\n9 Desember 2026", 8.2, 4.15, 4.2, 1.0, size=11, color=RGBColor(0xD8, 0xE2, 0xEA))
add_text(s, "Dataset: Diabetes 130-US Hospitals  |  101.766 encounter  |  CC BY 4.0", 0.85, 6.72, 11.6, 0.3, size=9, color=RGBColor(0x8F, 0xA9, 0xC2))
notes(s, "Perkenalkan topik, tujuan UTS, dan posisi baseline dalam proyek empat algoritma.")

# 2 Background
s = add_slide("Readmisi 30 hari: masalah nyata, data tidak seimbang", "Latar belakang")
add_paragraphs(s, [
    "Readmisi 30 hari adalah indikator mutu layanan dan sumber biaya yang signifikan.",
    "Pasien diabetes berisiko tinggi: komplikasi, komorbiditas, dan pengelolaan obat kompleks.",
    "Data EHR besar menuntut pipeline yang dapat diskalakan dan reproducible.",
    "Masalah utama: kelas readmisi <30 hari hanya 11,2% dari seluruh encounter.",
], 0.85, 1.55, 6.05, 3.5, size=16.5, bullet=True, gap=12)
add_rect(s, 7.15, 1.45, 5.45, 5.05, NAVY, line=None)
add_text(s, "Tiga angka pembuka", 7.48, 1.75, 4.8, 0.35, size=12, bold=True, color=RGBColor(0x8F, 0xD4, 0xD4))
add_text(s, "101.766", 7.48, 2.25, 4.8, 0.7, size=34, bold=True, color=WHITE)
add_text(s, "encounter dalam dataset", 7.48, 2.95, 4.8, 0.3, size=15, color=RGBColor(0xC9, 0xD6, 0xE2))
add_text(s, "11,2%", 7.48, 3.55, 4.8, 0.7, size=34, bold=True, color=RGBColor(0xF2, 0xB3, 0x8F))
add_text(s, "kelas readmisi <30 hari", 7.48, 4.25, 4.8, 0.3, size=15, color=RGBColor(0xC9, 0xD6, 0xE2))
add_text(s, "2.426", 7.48, 4.85, 4.8, 0.7, size=34, bold=True, color=WHITE)
add_text(s, "baris dikarantina (expired/hospice/invalid)", 7.48, 5.55, 4.8, 0.55, size=13, color=RGBColor(0xC9, 0xD6, 0xE2))
add_rect(s, 0.85, 5.0, 6.05, 1.55, LIGHT, line=MID)
add_text(s, "Penelitian terkait", 0.98, 5.08, 5.7, 0.25, size=10, bold=True, color=TEAL)
add_paragraphs(s, [
    "Dritsas 2025: Spark skalabel linear (3 benchmark).",
    "Emi-Johnson 2025: UCI 101.766; XGBoost AUC 0,667.",
    "Jharbade 2026: H-SMOTE-GAN; AUC 0,656; F1 minoritas 0,249.",
    "Liu 2024: GWO + RF/XGB; F1 0,83-0,84. Mishra 2025: 352 rekam; F1 0,85.",
    "Celah: baseline PySpark transparan + metrik kelas minoritas.",
], 0.98, 5.33, 5.75, 1.15, size=8.6, bullet=True, gap=1, line_spacing=1.0)
add_footer_note(s, "Sumber: profiling dataset, hasil pipeline, dan lima penelitian terkait.")
notes(s, "Tekankan akurasi saja berbahaya ketika kelas positif minoritas; sebutkan lima penelitian terkait dan celah baseline transparan.")

# 3 Objectives
s = add_slide("Tujuan UTS: baseline yang jujur dan dapat diaudit", "Arah proyek")
cards = [
    ("01", "Pipeline", "Bronze, Silver, Gold, Quarantine; pemrosesan PySpark dan penyimpanan Parquet."),
    ("02", "Baseline", "Logistic Regression dengan 40 fitur dan evaluasi metrik kelas positif."),
    ("03", "Validitas", "Split patient-level 80/20 untuk mencegah kebocoran antar-encounter."),
    ("04", "Fondasi UAS", "Menyiapkan perbandingan DT, RF, dan GBT pada tahap berikutnya."),
]
for i, (number, head, body) in enumerate(cards):
    x = 0.85 + (i % 2) * 6.05
    y = 1.55 + (i // 2) * 2.25
    add_rect(s, x, y, 5.55, 1.9, LIGHT, line=MID)
    add_text(s, number, x + 0.22, y + 0.18, 0.6, 0.4, size=20, bold=True, color=TEAL)
    add_text(s, head, x + 0.9, y + 0.18, 4.2, 0.35, size=17, bold=True, color=NAVY)
    add_text(s, body, x + 0.9, y + 0.68, 4.35, 0.95, size=12.5, color=GRAY, line_spacing=1.05)
add_footer_note(s, "Batasan: satu mesin lokal; UTS hanya baseline; target biner <30 hari vs lainnya.")
notes(s, "Jelaskan mengapa UTS fokus pada baseline, bukan mengejar model terbaik.")

# 4 Dataset
s = add_slide("Dataset: 101.766 encounter, 50 kolom, 18,3 MB", "Data")
add_paragraphs(s, [
    "UCI Diabetes 130-US Hospitals for Years 1999-2008.",
    "Lisensi CC BY 4.0; DOI 10.24432/C5230J.",
    "Target awal: NO, >30, <30; dibinerkan menjadi <30 vs lainnya.",
    "71.518 pasien unik; split harus pada level pasien.",
    "Sumber: 130 rumah sakit di Amerika Serikat.",
], 0.85, 1.6, 5.7, 3.9, size=15.5, bullet=True, gap=11)
rows = [
    ("Volume", "101.766 x 50; 18,3 MB"),
    ("Velocity", "Retrospektif, statis"),
    ("Variety", "Numerik, kategori, ICD-9"),
    ("Veracity", "7 kolom missing"),
    ("Value", "Prediksi risiko readmisi"),
]
y = 1.45
for i, (k, v) in enumerate(rows):
    add_rect(s, 7.0, y, 5.55, 0.8, TEAL_LIGHT if i % 2 == 0 else LIGHT, line=MID)
    add_text(s, k, 7.2, y + 0.12, 1.5, 0.3, size=11, bold=True, color=TEAL)
    add_text(s, v, 8.7, y + 0.11, 3.6, 0.4, size=11.5, color=NAVY)
    y += 0.92
add_footer_note(s, "Tabel lengkap dan profiling per kolom tersedia di laporan.")
notes(s, "Tekankan 5V dan alasan dataset masuk rentang 50k-200k baris.")

# 5 Pipeline
s = add_slide("Pipeline berlapis: dari data mentah ke data siap model", "Metodologi")
stages = [
    ("BRONZE", "Ingest CSV\nschema + sample", NAVY),
    ("SILVER", "Bersihkan\nvalidasi + fitur", NAVY2),
    ("QUARANTINE", "2.426 baris\naudit alasan", ORANGE),
    ("GOLD", "Split pasien\nencoding + label", TEAL),
]
for i, (head, body, color) in enumerate(stages):
    x = 0.75 + i * 3.12
    add_rect(s, x, 1.55, 2.75, 1.75, color)
    add_text(s, head, x + 0.18, 1.72, 2.4, 0.25, size=10.5, bold=True, color=WHITE if color != ORANGE else WHITE)
    add_text(s, body, x + 0.18, 2.08, 2.4, 0.8, size=13, color=WHITE, line_spacing=1.05)
    if i < 3:
        add_text(s, "->", x + 2.77, 2.15, 0.35, 0.4, size=20, bold=True, color=TEAL)
add_paragraphs(s, [
    "Drop: weight (96,86% missing), payer_code (39,56%), medical_specialty (49,08%); examide, citoglipton (konstan).",
    "Karantina: expired/hospice, gender invalid, LOS di luar 1-14, target hilang.",
    "99.340 baris bersih -> 79.455 train / 19.885 test; positif 9.052 / 2.262.",
    "Fitur: 9 numerik + 31 kategorikal; race dan gender tidak dipakai.",
], 0.85, 3.75, 11.7, 2.3, size=13.5, bullet=True, gap=7)
add_footer_note(s, "Semua tahap disimpan agar hasil dapat direproduksi dan diaudit.")
notes(s, "Jelaskan alur dan keputusan pembersihan yang paling berpengaruh.")

# 6 EDA 1
s = add_slide("Ketidakseimbangan kelas dan missing values", "EDA 1")
add_rect(s, 0.55, 1.42, 12.25, 4.55, LIGHT, line=MID)
add_picture_fit(s, "eda_01_02.png", 0.75, 1.58, 11.85, 4.2)
add_rect(s, 0.75, 6.06, 5.85, 0.55, WHITE, line=MID)
add_text(s, "Hanya 11,2% encounter adalah readmisi <30 hari.", 0.92, 6.18, 5.5, 0.3, size=11.5, bold=True, color=ORANGE)
add_rect(s, 6.8, 6.06, 5.85, 0.55, WHITE, line=MID)
add_text(s, "weight 96,86% missing -> kolom dihapus.", 6.97, 6.18, 5.5, 0.3, size=11.5, bold=True, color=ORANGE)
add_footer_note(s, "Gambar: distribusi target (kiri) dan proporsi missing values (kanan).")
notes(s, "Hubungkan imbalance dengan pemilihan metrik di slide hasil.")

# 7 EDA 2
s = add_slide("Readmisi tinggi di beberapa kelompok usia; LOS pendek dominan", "EDA 2")
add_rect(s, 0.55, 1.42, 12.25, 4.55, LIGHT, line=MID)
add_picture_fit(s, "eda_03_04.png", 0.75, 1.58, 11.85, 4.2)
add_rect(s, 0.75, 6.06, 5.85, 0.55, WHITE, line=MID)
add_text(s, "Usia 80-90: readmisi 12,08%; 70-80: 11,77%.", 0.92, 6.18, 5.5, 0.3, size=11.5, bold=True, color=TEAL)
add_rect(s, 6.8, 6.06, 5.85, 0.55, WHITE, line=MID)
add_text(s, "62,02% encounter dirawat 1-4 hari; median 4 hari.", 6.97, 6.18, 5.5, 0.3, size=11.5, bold=True, color=TEAL)
add_footer_note(s, "Gambar: readmission rate per kelompok usia (kiri) dan distribusi LOS (kanan).")
notes(s, "Tekankan bahwa kelompok 20-30 punya rate tinggi tetapi sampelnya kecil.")

# 8 Baseline setup
s = add_slide("Baseline: Logistic Regression di PySpark MLlib", "Setup")
add_paragraphs(s, [
    "40 fitur: 9 numerik + 31 kategorikal.",
    "StringIndexer -> OneHotEncoder(dropLast) -> StandardScaler.",
    "Split patient-level 80/20, seed 42, hash pasien.",
    "LR: maxIter=50, regParam=0,01, threshold=0,5.",
    "3 run latih; metrik dihitung pada test 19.885 baris.",
], 0.85, 1.6, 6.2, 3.8, size=15, bullet=True, gap=10)
add_rect(s, 7.25, 1.45, 5.25, 4.95, NAVY)
add_text(s, "Konfigurasi", 7.55, 1.72, 4.6, 0.3, size=11, bold=True, color=RGBColor(0x8F, 0xD4, 0xD4))
config = [
    ("Lingkungan", ENVIRONMENT),
    ("Spark", f"{PYSPARK_VERSION}, {SPARK_MASTER}"),
    ("Driver", "4 GB, shuffle 8"),
    ("Python / Java", f"{PYTHON_VERSION} / {JAVA_VERSION}"),
    ("CPU", f"{CORES} logical"),
]
y = 2.15
for k, v in config:
    add_text(s, k, 7.55, y, 1.35, 0.3, size=10, color=RGBColor(0x8F, 0xA9, 0xC2))
    add_text(s, v, 8.9, y - 0.02, 3.2, 0.3, size=11, bold=True, color=WHITE)
    y += 0.62
add_footer_note(s, "Baseline sengaja tanpa tuning agresif agar menjadi pembanding yang adil.")
notes(s, "Jelaskan fitur, split, dan konfigurasi; sebutkan batasan satu mesin.")

# 9 Results
s = add_slide("Hasil: accuracy tinggi, tetapi deteksi readmisi sangat rendah", "Hasil baseline")
add_kpi(s, "ACCURACY", f"{pct('accuracy')}%", f"baseline trivial: {pct_value(TRIVIAL_ACC)}%", 0.55, 1.45, 2.95, 1.55)
add_kpi(s, "F1 WEIGHTED", f"{pct('f1_weighted')}%", "didominasi kelas negatif", 3.68, 1.45, 2.95, 1.55)
add_kpi(s, "ROC-AUC", f"{pct('roc_auc')}%", "daya pisah moderat", 0.55, 3.15, 2.95, 1.55)
add_kpi(s, "PR-AUC", f"{pct('pr_auc')}%", f"{PR_RATIO}x prevalensi positif", 3.68, 3.15, 2.95, 1.55, color=ORANGE)
add_rect(s, 7.0, 1.45, 5.5, 5.0, LIGHT, line=MID)
add_picture_fit(s, "05_confusion_matrix.png", 7.25, 1.7, 4.9, 3.9)
add_text(s, f"TN {num('tn')}   |   FP {num('fp')}   |   FN {num('fn')}   |   TP {num('tp')}", 7.45, 5.75, 4.6, 0.3, size=10, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
add_rect(s, 0.55, 4.95, 6.08, 1.45, RGBColor(0xFB, 0xEC, 0xE8), line=RGBColor(0xE8, 0xB4, 0xA6))
add_text(s, "Recall positif", 0.78, 5.12, 2.3, 0.3, size=10, bold=True, color=RED)
add_text(s, f"{pct('recall_positive')}%", 0.78, 5.38, 2.3, 0.55, size=30, bold=True, color=RED)
add_text(s, f"{num('tp')} dari {fmt_int(M['tp'] + M['fn'])} readmisi tertangkap; {num('fn')} terlewat.", 3.0, 5.35, 3.4, 0.7, size=11.5, color=NAVY)
add_footer_note(s, "Sumber: baseline_metrics.json; test 19.885 baris.")
notes(s, "Tekankan kontras accuracy vs recall; ini inti pembahasan.")

# 10 Discussion
s = add_slide("Mengapa accuracy menyesatkan?", "Pembahasan")
add_rect(s, 0.85, 1.5, 5.4, 1.55, NAVY)
add_text(s, f"{pct('accuracy', 1)}% akurat", 1.1, 1.7, 4.9, 0.6, size=30, bold=True, color=WHITE)
add_text(s, f"tetapi model hanya memprediksi {M['tp'] + M['fp']} dari {num('test_rows')} encounter sebagai readmisi.", 1.1, 2.33, 4.85, 0.55, size=12.5, color=RGBColor(0xC9, 0xD6, 0xE2))
add_paragraphs(s, [
    "Model hampir selalu memprediksi kelas negatif; specificity 99,76%.",
    f"F1 positif hanya {pct_value(F1_POS)}%; PR-AUC {pct('pr_auc')}% belum cukup untuk skrining.",
    "Penyebab: imbalance 11,4%, threshold 0,5, model linear, tanpa class weighting.",
    f"Waktu latih: {fmt_sec(M['train_time_mean_sec'])} +/- {fmt_sec(M['train_time_std_sec'])} detik (3 run); run pertama lebih lambat karena JVM warm-up.",
    "Keterbatasan: satu mesin, data lama, belum ada validasi eksternal.",
], 6.55, 1.55, 5.95, 4.6, size=14, bullet=True, gap=11)
add_footer_note(s, "Accuracy bukan metrik utama untuk masalah readmisi yang tidak seimbang.")
notes(s, "Bahas accuracy paradox dan implikasi klinis dari 2.220 readmisi yang terlewat.")

# 11 Plan
s = add_slide("Rencana UAS: model, metrik, dan skenario", "Lanjutan")
models = [("LR", "Baseline"), ("DT", "Interpretable"), ("RF", "Ensemble"), ("GBT", "Boosting")]
for i, (abbr, desc) in enumerate(models):
    x = 0.75 + i * 3.12
    add_rect(s, x, 1.5, 2.75, 1.35, TEAL_LIGHT if i == 0 else LIGHT, line=MID)
    add_text(s, abbr, x + 0.2, 1.66, 0.9, 0.45, size=24, bold=True, color=TEAL)
    add_text(s, desc, x + 1.2, 1.73, 1.35, 0.3, size=11.5, bold=True, color=NAVY)
    add_text(s, "class weight / threshold" if i > 0 else "pembanding", x + 0.2, 2.25, 2.35, 0.25, size=9.5, color=GRAY)
add_paragraphs(s, [
    "Model: Logistic Regression, Decision Tree, Random Forest, GBT.",
    "Metrik: PR-AUC, recall positif, F1 positif, ROC-AUC, waktu latih.",
    "Skenario: CSV vs Parquet; pandas + scikit-learn vs PySpark + MLlib (algoritma sama).",
    "Skala: subset 10%-100%; variasi jumlah partisi; 3 run per pengukuran.",
    "Target: menemukan trade-off terbaik antara recall dan precision.",
], 0.85, 3.15, 11.9, 2.55, size=14.5, bullet=True, gap=8)
add_rect(s, 0.85, 5.75, 11.9, 0.72, TEAL_LIGHT, line=MID)
add_text(s, "Kriteria pemilihan model UAS: recall positif tinggi dengan precision yang dapat diterima, bukan accuracy tertinggi.", 1.05, 5.93, 11.5, 0.3, size=13, bold=True, color=NAVY)
add_footer_note(s, "Fokus UAS: bukan hanya model terbaik, tetapi bukti pemrosesan dan evaluasi yang dapat dipertanggungjawabkan.")
notes(s, "Tutup dengan rencana yang konkret dan metrik yang akan dilaporkan.")

# 12 Conclusion + refs
s = add_slide("Kesimpulan", "Penutup")
add_paragraphs(s, [
    "Pipeline PySpark berhasil dibangun dan dijalankan pada 101.766 encounter.",
    "99.340 baris siap model; split patient-level 80/20 mencegah leakage.",
    "Baseline akurat secara overall, tetapi lemah dalam mendeteksi readmisi.",
    "Tahap UAS akan membandingkan DT, RF, dan GBT dengan metrik kelas positif.",
], 0.75, 1.5, 6.15, 3.4, size=14.5, bullet=True, gap=10)
add_rect(s, 7.15, 1.45, 5.4, 5.1, LIGHT, line=MID)
add_text(s, "Referensi utama", 7.42, 1.66, 4.8, 0.3, size=11, bold=True, color=TEAL)
refs = [
    "Dritsas & Trigka (2025). IEEE Access. doi:10.1109/ACCESS.2025.3552042",
    "Emi-Johnson & Nkrumah (2025). Cureus. doi:10.7759/cureus.82437",
    "Jharbade & Mathur (2026). IJCA. doi:10.1080/1206212X.2026.2709589",
    "Liu et al. (2024). JMAI. doi:10.21037/jmai-24-70",
    "Mishra et al. (2025). CBM. doi:10.1016/j.compbiomed.2025.110616",
]
add_paragraphs(s, refs, 7.42, 2.05, 4.75, 3.8, size=8.5, color=GRAY, gap=6, line_spacing=1.0)
add_text(s, "Dataset: doi.org/10.24432/C5230J", 7.42, 5.95, 4.75, 0.25, size=8.5, color=GRAY)
add_text(s, "Terima kasih.", 0.75, 5.5, 4.0, 0.4, size=20, bold=True, color=NAVY)
add_footer_note(s, "Semua anggota wajib berkontribusi dan tampil saat presentasi.")
notes(s, "Akhiri dengan kesimpulan dan ajakan diskusi.")

prs.save(OUT)
print(OUT)


