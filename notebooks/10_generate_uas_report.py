from pathlib import Path
import json

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")
REPORT_DIR = ROOT / "reports"
FIG_DIR = REPORT_DIR / "figures"
TABLE_DIR = REPORT_DIR / "tables"
OUT = REPORT_DIR / "BD2026_U1_Kel02_UAS_Laporan.docx"

METRICS = json.loads((TABLE_DIR / "baseline_metrics.json").read_text(encoding="utf-8"))
M = METRICS
DARK = RGBColor(0x0B, 0x1F, 0x3A)
ACCENT = RGBColor(0x0F, 0x6E, 0x7A)
GRAY = RGBColor(0x55, 0x5F, 0x6D)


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
DIFF_PP = f"{abs(M['accuracy'] - TRIVIAL_ACC) * 100:.3f}".replace(".", ",")
ENVIRONMENT = M.get("environment", "Local")
PYTHON_VERSION = M.get("python", "3.x")
PYSPARK_VERSION = M.get("pyspark", "4.x")
JAVA_VERSION = M.get("java", "17+")
if '"' in JAVA_VERSION:
    JAVA_VERSION = JAVA_VERSION.split('"')[1]
JAVA_VERSION = JAVA_VERSION.replace("java version ", "").strip()
CORES = M.get("cores", "n/a")
SPARK_MASTER = M.get("spark_master", "local[*]")
OUTPUT_LOCATION = "Google Drive" if ENVIRONMENT == "Google Colab" else "folder proyek lokal"


def set_run_font(run, size=12, bold=None, italic=None, color=None, name="Times New Roman"):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def polish_paragraph(p, space_after=6, line=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    p.alignment = align


def add_body(doc, text, first_indent=True, space_after=6):
    p = doc.add_paragraph()
    polish_paragraph(p, space_after=space_after)
    if first_indent:
        p.paragraph_format.first_line_indent = Cm(1.0)
    run = p.add_run(text)
    set_run_font(run, 12)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    polish_paragraph(p, space_after=3)
    run = p.add_run(text)
    set_run_font(run, 12)
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    polish_paragraph(p, space_after=8 if level == 1 else 5, line=1.15, align=WD_ALIGN_PARAGRAPH.LEFT)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    if level == 1:
        set_run_font(run, 14, bold=True, color=DARK)
        p.paragraph_format.space_before = Pt(10)
    else:
        set_run_font(run, 12, bold=True, color=DARK)
        p.paragraph_format.space_before = Pt(6)
    return p


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_text(cell, text, bold=False, size=9.5, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run(str(text))
    set_run_font(run, size, bold=bold)


def add_table(doc, headers, rows, widths=None, align_center=True, font_size=9.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        set_cell_text(hdr[i], h, bold=True, size=font_size, align=WD_ALIGN_PARAGRAPH.CENTER)
        shade_cell(hdr[i], "D9EAF0")
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(
                cells[i],
                value,
                bold=False,
                size=font_size,
                align=WD_ALIGN_PARAGRAPH.CENTER if align_center else WD_ALIGN_PARAGRAPH.LEFT,
            )
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    return table


def add_caption(doc, text):
    p = doc.add_paragraph()
    polish_paragraph(p, space_after=8, line=1.0, align=WD_ALIGN_PARAGRAPH.CENTER)
    run = p.add_run(text)
    set_run_font(run, 9, italic=True, color=GRAY)


def add_figure(doc, filename, width_inches, caption):
    p = doc.add_paragraph()
    polish_paragraph(p, space_after=2, line=1.0, align=WD_ALIGN_PARAGRAPH.CENTER)
    run = p.add_run()
    run.add_picture(str(FIG_DIR / filename), width=Inches(width_inches))
    add_caption(doc, caption)


def add_page_number_footer(section):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Halaman ")
    set_run_font(run, 9, color=GRAY)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run2 = p.add_run()
    set_run_font(run2, 9, color=GRAY)
    run2._r.append(fld_begin)
    run2._r.append(instr)
    run2._r.append(fld_end)


doc = Document()

section = doc.sections[0]
section.page_width = Cm(21.0)
section.page_height = Cm(29.7)
section.top_margin = Cm(2.5)
section.bottom_margin = Cm(2.5)
section.left_margin = Cm(3.0)
section.right_margin = Cm(2.5)
section.different_first_page_header_footer = True
add_page_number_footer(section)

header = section.header
hp = header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("Laporan UAS Big Data | Perbandingan Model dan Pemrosesan")
set_run_font(hr, 8.5, color=GRAY)

style = doc.styles["Normal"]
style.font.name = "Times New Roman"
style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
style.font.size = Pt(12)

# Cover
for _ in range(2):
    doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("LAPORAN UJIAN AKHIR SEMESTER")
set_run_font(r, 15, bold=True, color=DARK)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("MATA KULIAH BIG DATA")
set_run_font(r, 15, bold=True, color=DARK)

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.line_spacing = 1.15
r = p.add_run("PREDIKSI READMISI PASIEN DIABETES\nDALAM 30 HARI MENGGUNAKAN PYSPARK MLLIB:")
set_run_font(r, 17, bold=True, color=DARK)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.line_spacing = 1.15
r = p.add_run("PERBANDINGAN LOGISTIC REGRESSION, DECISION TREE,\nRANDOM FOREST, DAN GRADIENT-BOOSTED TREES")
set_run_font(r, 15, bold=True, color=DARK)

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Perbandingan Empat Model dan Dua Skenario Pemrosesan")
set_run_font(r, 12, italic=True, color=ACCENT)

for _ in range(2):
    doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Disusun oleh:")
set_run_font(r, 12, bold=True)
members = [
    ("Alsya Arisca Putri", "240705067"),
    ("Salsabila Asy Syifa", "240706035"),
    ("Dayan Fhuri", "240705121"),
    ("Nazwa Salsabila", "240705139"),
]
for name, nim in members:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run(f"{name}  |  {nim}")
    set_run_font(r, 11)

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Kelompok 02  |  Kelas U1")
set_run_font(r, 11, bold=True)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Dosen Pengampu: Dr. Muhammad Chaidir, S.Kom., M.Kom.")
set_run_font(r, 11)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("16 Desember 2026")
set_run_font(r, 11)

doc.add_page_break()

# Abstract
add_heading(doc, "ABSTRAK", 1)
add_body(
    doc,
    "Readmisi rumah sakit dalam 30 hari merupakan indikator mutu layanan sekaligus sumber biaya "
    "yang signifikan. Pasien diabetes termasuk kelompok berisiko tinggi sehingga model prediktif "
    "yang transparan dan dapat diskalakan diperlukan. Penelitian ini membandingkan Logistic Regression, "
    "Decision Tree, Random Forest, dan Gradient-Boosted Trees pada dataset Diabetes 130-US Hospitals "
    "(101.766 encounter, 50 kolom) menggunakan PySpark MLlib. Setelah pembersihan, 99.340 encounter "
    "digunakan dengan pembagian patient-level 80/20; train berisi 79.455 baris (9.052 positif) dan test "
    "19.885 baris (2.262 positif). Class weighting diterapkan untuk menangani ketidakseimbangan kelas, "
    "dan hyperparameter dituning dengan TrainValidationSplit serta metrik PR-AUC. Hasil menunjukkan "
    "Gradient-Boosted Trees memiliki PR-AUC tertinggi (21,78%), diikuti Logistic Regression (21,56%), "
    "Random Forest (20,49%), dan Decision Tree (13,18%). Logistic Regression memiliki accuracy (67,39%) "
    "dan ROC-AUC (66,37%) tertinggi. Dibandingkan baseline UTS, PR-AUC relatif setara, tetapi recall "
    "positif meningkat dari 1,86% menjadi 54,11-59,73% dengan konsekuensi kenaikan false positive. "
    "Pada perbandingan pemrosesan, Parquet 9,1 kali lebih kecil dan 4,2 kali lebih cepat dibaca daripada "
    "CSV, sedangkan pandas + scikit-learn 2,7 kali lebih cepat daripada PySpark pada 100% data. Temuan "
    "ini menunjukkan bahwa pemilihan model dan alat harus mempertimbangkan metrik kelas minoritas, "
    "skala data, dan biaya komputasi secara bersamaan.",
)
p = doc.add_paragraph()
polish_paragraph(p, space_after=8)
r = p.add_run("Kata kunci: ")
set_run_font(r, 12, bold=True)
r = p.add_run("readmisi diabetes, PySpark, perbandingan model, ketidakseimbangan kelas, Parquet")
set_run_font(r, 12)

# Bab I
add_heading(doc, "BAB I  PENDAHULUAN", 1)
add_heading(doc, "1.1  Latar Belakang", 2)
add_body(
    doc,
    "Readmisi dalam 30 hari menjadi salah satu indikator utama kualitas layanan rumah sakit karena "
    "mencerminkan efektivitas perawatan, kesiapan pasien pulang, dan koordinasi layanan lanjutan. "
    "Pasien diabetes memiliki risiko readmisi yang tinggi akibat komplikasi kronis, komorbiditas, "
    "serta kebutuhan pengelolaan obat dan gaya hidup yang kompleks. Mishra et al. (2025) menunjukkan "
    "bahwa machine learning dapat digunakan untuk memprediksi readmisi 30 hari pada pasien diabetes, "
    "sedangkan Emi-Johnson dan Nkrumah (2025) menekankan potensi data electronic health record (EHR) "
    "untuk membangun model risiko yang lebih personal.",
)
add_body(
    doc,
    "Volume data EHR yang besar menuntut alat pemrosesan yang mampu menangani data tabular, "
    "kategorikal, dan missing values secara terdistribusi. Apache Spark MLlib menyediakan pipeline "
    "machine learning yang dapat dijalankan pada data besar dan mudah direproduksi (Dritsas & Trigka, "
    "2025). Meskipun demikian, pemilihan model tidak cukup hanya berhenti pada accuracy. Pada kasus "
    "readmisi, kelas positif umumnya minoritas sehingga model dapat terlihat akurat hanya karena "
    "memprediksi kelas mayoritas. Jharbade dan Mathur (2026) menyoroti bahwa ketidakseimbangan kelas "
    "merupakan tantangan utama dalam prediksi readmisi diabetes dan perlu ditangani secara eksplisit.",
)
add_body(
    doc,
    "Laporan ini merupakan lanjutan dari studi baseline pada tahap UAS. Fokusnya adalah "
    "membandingkan empat algoritma dan dua skenario pemrosesan secara adil pada pembagian data "
    "patient-level yang sama, dengan metrik yang sesuai untuk kelas minoritas. Dengan cara ini, "
    "hasil baseline UTS menjadi pembanding yang adil bagi Logistic Regression, Decision Tree, "
    "Random Forest, dan Gradient-Boosted Trees pada tahap UAS.",
)
add_heading(doc, "1.2  Rumusan Masalah", 2)
add_bullet(doc, "Bagaimana performa Logistic Regression, Decision Tree, Random Forest, dan Gradient-Boosted Trees pada data readmisi diabetes dengan pembagian patient-level?")
add_bullet(doc, "Bagaimana pengaruh class weighting terhadap recall, precision, dan F1 kelas readmisi dibandingkan baseline UTS?")
add_bullet(doc, "Bagaimana perbandingan CSV versus Parquet serta pandas + scikit-learn versus PySpark + MLlib pada data yang sama?")
add_heading(doc, "1.3  Tujuan", 2)
add_bullet(doc, "Membandingkan empat algoritma klasifikasi dengan fitur, pembagian data, dan protokol evaluasi yang sama.")
add_bullet(doc, "Mengukur trade-off antara recall kelas minoritas dan false positive setelah class weighting.")
add_bullet(doc, "Mengevaluasi dua skenario pemrosesan dengan pengukuran berulang dan analisis overhead.")
add_heading(doc, "1.4  Manfaat", 2)
add_body(
    doc,
    "Secara akademik, penelitian ini menyediakan contoh evaluasi model readmisi yang menekankan "
    "kebocoran data patient-level dan metrik kelas minoritas. Secara praktis, pipeline dan baseline "
    "dapat digunakan sebagai titik awal untuk menguji model yang lebih kompleks pada data yang sama "
    "tanpa mengulang proses pembersihan dari awal.",
)
add_heading(doc, "1.5  Batasan", 2)
add_bullet(doc, "Dataset berasal dari satu sistem rumah sakit di Amerika Serikat periode 1999-2008 sehingga hasil tidak dapat digeneralisasi langsung ke populasi lain.")
add_bullet(doc, "Target dibinerkan menjadi readmisi <30 hari versus lainnya; readmisi >30 hari dan tanpa readmisi digabung sebagai kelas negatif.")
add_bullet(doc, "Eksperimen UAS menguji empat model dengan hyperparameter tuning terbatas dan class weighting.")
add_bullet(doc, "Eksperimen dijalankan pada Google Colab dengan dua vCPU, bukan klaster Spark multi-node.")

# Bab II
add_heading(doc, "BAB II  TINJAUAN PUSTAKA", 1)
add_heading(doc, "2.1  Readmisi 30 Hari dan Machine Learning", 2)
add_body(
    doc,
    "Readmisi 30 hari dipengaruhi oleh faktor klinis, sosial, dan sistem layanan. Model prediktif "
    "bertujuan mengidentifikasi pasien berisiko tinggi sebelum pulang agar intervensi dapat dilakukan "
    "lebih awal. Liu et al. (2024) membandingkan beberapa model machine learning untuk readmisi pasien "
    "diabetes dan menunjukkan bahwa performa antar-model dapat berbeda bergantung pada fitur, "
    "preprocessing, dan metrik evaluasi. Temuan tersebut menjadi alasan untuk tidak mengandalkan satu "
    "model tunggal tanpa pembanding.",
)
add_body(
    doc,
    "Mishra et al. (2025) menempatkan prediksi readmisi diabetes dalam konteks manajemen layanan, "
    "sedangkan Emi-Johnson dan Nkrumah (2025) menggunakan data EHR untuk memprediksi readmisi 30 hari. "
    "Keduanya menegaskan bahwa data klinis rutin memiliki sinyal yang cukup untuk pemodelan risiko, "
    "tetapi kualitas data dan definisi target sangat menentukan hasil.",
)
add_heading(doc, "2.2  Apache Spark dan PySpark MLlib", 2)
add_body(
    doc,
    "Apache Spark memungkinkan pemrosesan data terdistribusi dengan API DataFrame dan MLlib. "
    "Dritsas dan Trigka (2025) merangkum penerapan machine learning pada big data dengan Apache Spark "
    "dan menyoroti keunggulan pipeline yang dapat menangani volume besar serta berbagai format data. "
    "Dalam proyek ini, PySpark digunakan untuk membaca CSV, menyimpan data antara dalam Parquet, "
    "melakukan transformasi kolom, dan melatih Logistic Regression. Parquet dipilih karena menyimpan "
    "skema dan lebih efisien untuk pembacaan berulang dibanding CSV.",
)
add_heading(doc, "2.3  Ketidakseimbangan Kelas dan Metrik Evaluasi", 2)
add_body(
    doc,
    "Pada dataset readmisi, kejadian readmisi <30 hari jauh lebih sedikit daripada kejadian lainnya. "
    "Akibatnya, model yang hampir selalu memprediksi kelas negatif dapat memperoleh accuracy tinggi. "
    "Jharbade dan Mathur (2026) menunjukkan bahwa ketidakseimbangan kelas perlu ditangani melalui "
    "strategi sintesis, ensemble, atau cost-sensitive learning. Oleh karena itu, evaluasi dalam laporan "
    "ini tidak hanya memakai accuracy, tetapi juga precision, recall, F1 kelas positif, ROC-AUC, dan "
    "PR-AUC. PR-AUC lebih informatif ketika kelas positif minoritas karena fokus pada kualitas "
    "peringkat kelas positif.",
)
add_heading(doc, "2.4  Posisi Penelitian", 2)
add_body(
    doc,
    "Penelitian terdahulu umumnya berfokus pada pencapaian performa model atau perbandingan algoritma. "
    "Celah yang ingin diisi oleh proyek ini adalah transparansi baseline pada pipeline PySpark yang "
    "eksplisit menangani kualitas data, pemisahan pasien, dan pelaporan metrik kelas minoritas. "
    "Dengan demikian, laporan ini tidak mengklaim model terbaik, tetapi menyediakan baseline yang "
    "dapat diaudit dan dibandingkan secara adil pada tahap UAS.",
)
add_body(
    doc,
    "Tabel 1 merangkum lima penelitian terkait yang menjadi pembanding utama. Kolom dataset dan "
    "ukuran menunjukkan skala data, kolom metode menunjukkan algoritma dan platform, sedangkan kolom "
    "hasil dan keterbatasan menunjukkan celah yang ingin diisi oleh proyek ini.",
)
add_table(
    doc,
    ["Penelitian", "Dataset & ukuran", "Metode/platform", "Hasil utama", "Keterbatasan"],
    [
        ("Dritsas & Trigka (2025)", "Tiga benchmark (NYC Taxi, Netflix Prize, Higgs Boson); ukuran tidak dirinci di abstrak", "LinR/RF/GBT/SVR/KNN; Spark MLlib", "Spark skalabel; waktu naik linear; metrik regresi/klasifikasi", "Bukan readmisi; detail tuning terbatas"),
        ("Emi-Johnson & Nkrumah (2025)", "UCI Diabetes 130-US; 101.766 encounter", "LR, RF, XGBoost, DNN; data EHR", "XGBoost AUC 0,667; LR 0,642; RF 0,630; DNN 0,579", "Satu dataset; tanpa validasi temporal"),
        ("Jharbade & Mathur (2026)", "UCI Diabetes 130-US; 101.766 encounter", "H-SMOTE-GAN + stacking XGB/ANN/RF; cost-sensitive", "AUC 0,656; F1 minoritas 0,249; sensitivity 0,602", "Kompleks; satu dataset; perlu kalibrasi"),
        ("Liu et al. (2024)", "UCI Diabetes 130-US; 101.766 encounter", "11 model (RF, XGB, DT, SVM, LSTM) + GWO", "RF/XGB F1 0,83-0,84; accuracy 0,88", "Satu dataset; GWO mahal; tanpa validasi eksternal"),
        ("Mishra et al. (2025)", "Klinik diabetes Varanasi; 352 rekam", "LR, DT, RF, XGBoost", "XGBoost P 0,84/R 0,87/F1 0,85; RF AUC 0,94", "Sampel kecil; satu klinik"),
    ],
    widths=[2.6, 2.8, 3.8, 3.3, 2.9],
    align_center=False,
    font_size=8.5,
)
add_caption(doc, "Tabel 1. Ringkasan penelitian terkait")


import pandas as pd

UAS = json.loads((REPORT_DIR / "artifacts" / "uas_summary.json").read_text(encoding="utf-8"))
MODELS = {row["model"]: row for row in UAS["model_results"]}
MODEL_ORDER = ["LogisticRegression", "DecisionTreeClassifier", "RandomForestClassifier", "GBTClassifier"]
MODEL_LABEL = {
    "LogisticRegression": "Logistic Regression",
    "DecisionTreeClassifier": "Decision Tree",
    "RandomForestClassifier": "Random Forest",
    "GBTClassifier": "Gradient-Boosted Trees",
}
CP = {row["format"]: row for row in UAS["processing_csv_parquet"]}
PS = UAS["processing_pandas_spark"]
BEST = max(MODELS.values(), key=lambda row: row["pr_auc"])
LR = MODELS["LogisticRegression"]
DT = MODELS["DecisionTreeClassifier"]
RF = MODELS["RandomForestClassifier"]
GBT = MODELS["GBTClassifier"]
PS_BY = {}
for row in PS:
    label = f"{int(row['fraction'] * 100)}%"
    PS_BY.setdefault(label, {})[row["framework"]] = row


def pv(value, digits=2):
    return f"{value * 100:.{digits}f}".replace(".", ",")


def sec(value, digits=2):
    return f"{value:.{digits}f}".replace(".", ",")


# Bab III
add_heading(doc, "BAB III  METODOLOGI", 1)
add_heading(doc, "3.1  Dataset dan Karakteristik 5V", 2)
add_body(
    doc,
    "Dataset yang digunakan adalah Diabetes 130-US Hospitals for Years 1999-2008 dari UCI Machine "
    "Learning Repository dengan DOI 10.24432/C5230J dan lisensi CC BY 4.0. Dataset berisi 101.766 "
    "encounter, 50 kolom, dan ukuran file sekitar 18,3 MB. Target awal terdiri atas tiga kategori "
    "(NO, >30, <30) dan dibinerkan menjadi label 1 untuk readmisi <30 hari serta label 0 untuk lainnya. "
    "Karakteristik 5V dataset dirangkum pada Tabel 2.",
)
add_table(
    doc,
    ["Dimensi 5V", "Karakteristik dataset"],
    [
        ("Volume", "101.766 baris x 50 kolom; 18,3 MB; cukup untuk simulasi pipeline lokal maupun Colab."),
        ("Velocity", "Data retrospektif statis; tidak ada streaming pada eksperimen ini."),
        ("Variety", "Numerik, kategorikal, ID, tanggal, dan kode diagnosis ICD-9."),
        ("Veracity", "Missing values pada 7 kolom; weight 96,86%, medical_specialty 49,08%, payer_code 39,56%."),
        ("Value", "Sinyal untuk prediksi risiko readmisi dan evaluasi mutu layanan."),
    ],
    widths=[3.0, 12.0],
    align_center=False,
    font_size=9.5,
)
add_caption(doc, "Tabel 2. Karakteristik dataset dalam kerangka 5V")

add_heading(doc, "3.2  Arsitektur Pipeline", 2)
add_body(
    doc,
    "Pipeline dibagi menjadi empat lapisan agar setiap perubahan dapat dilacak. Bronze menyimpan data "
    "mentah, Silver menyimpan data yang telah dibersihkan, Quarantine menyimpan baris yang tidak lolos "
    "validasi, dan Gold menyimpan data siap model. Pemisahan ini memudahkan audit dan reproduksi. "
    "Alur dari data mentah hingga model ditunjukkan pada Gambar 1.",
)
add_figure(doc, "pipeline_diagram.png", 6.0, "Gambar 1. Arsitektur pipeline Bronze-Silver-Gold-Quarantine")
add_body(
    doc,
    "Gold melakukan split patient-level dan menyiapkan fitur yang sama untuk seluruh eksperimen. "
    "Dengan demikian, perbedaan performa antar-model maupun antar-skenario pemrosesan tidak berasal "
    "dari perbedaan data atau pembagian train-test.",
)

add_heading(doc, "3.3  Pembersihan dan Rekayasa Fitur", 2)
add_body(
    doc,
    "Kolom weight, payer_code, dan medical_specialty dihapus karena missing values tinggi. Dua kolom "
    "konstan, yaitu examide dan citoglipton, juga dihapus. Encounter dengan discharge_disposition_id "
    "11, 13, 14, 19, 20, dan 21 dikarantina karena berkaitan dengan pasien meninggal atau hospice. "
    "Gender yang tidak valid dan length of stay di luar 1-14 hari juga dikarantina. Duplikasi "
    "berdasarkan encounter_id tidak ditemukan.",
)
add_body(
    doc,
    "Fitur numerik yang dipakai adalah age_numeric, time_in_hospital, num_lab_procedures, "
    "num_procedures, num_medications, number_outpatient, number_emergency, number_inpatient, dan "
    "number_diagnoses. Fitur kategorikal mencakup admission_type_id, discharge_disposition_id, "
    "admission_source_id, max_glu_serum, A1Cresult, 21 kolom obat, change, diabetesMed, serta tiga "
    "kelompok diagnosis ICD-9. Totalnya 40 fitur sebelum one-hot encoding. Kolom race dan gender tidak "
    "dipakai sebagai fitur untuk mengurangi risiko bias; patient_nbr dan encounter_id hanya dipakai "
    "untuk identifikasi dan split.",
)
add_body(
    doc,
    "Kode diagnosis ICD-9 dikelompokkan menjadi diabetes (250.x), sirkulasi (390-459), pernapasan "
    "(460-519), pencernaan (520-579), genitourinari (580-629), muskuloskeletal (710-739), cedera "
    "(800-999), dan kategori lain. StringIndexer mengubah kategori menjadi indeks, OneHotEncoder "
    "dengan dropLast=True menghindari kolinearitas, dan VectorAssembler menyusun 160 dimensi fitur "
    "yang digunakan oleh keempat model.",
)

add_heading(doc, "3.4  Pembagian Data, Model, dan Class Weighting", 2)
add_body(
    doc,
    "Pembagian data dilakukan pada level patient_nbr menggunakan hash pasien dengan seed 42 dan "
    "pmod 100. Sekitar 80% pasien masuk train dan 20% masuk test. Cara ini mencegah encounter dari "
    "pasien yang sama muncul di kedua himpunan. Setelah pembersihan, 79.455 baris masuk train "
    "(9.052 positif, 11,39%) dan 19.885 baris masuk test (2.262 positif, 11,38%).",
)
add_body(
    doc,
    "Empat algoritma dibandingkan pada fitur, pembagian data, dan protokol evaluasi yang sama. Untuk "
    "menangani ketidakseimbangan kelas, setiap model menerima weightCol berisi bobot invers frekuensi "
    "kelas pada data latih. Hyperparameter dituning di dalam train menggunakan TrainValidationSplit "
    "(80/20, seed 42, parallelism 2) dan metrik PR-AUC; test set hanya dievaluasi sekali setelah model "
    "terbaik per algoritma dipilih. Spesifikasi model dirangkum pada Tabel 3.",
)
add_table(
    doc,
    ["Model", "Kelas MLlib", "Ruang tuning", "Parameter tetap"],
    [
        ("Logistic Regression", "LogisticRegression", "regParam [0,01; 0,1]; elasticNetParam [0; 0,5]", "maxIter=50; weightCol"),
        ("Decision Tree", "DecisionTreeClassifier", "maxDepth [5; 10]; minInstancesPerNode [5; 20]", "seed=42; weightCol"),
        ("Random Forest", "RandomForestClassifier", "numTrees [50; 100]; maxDepth [5; 10]", "minInstancesPerNode=5; seed=42; weightCol"),
        ("Gradient-Boosted Trees", "GBTClassifier", "maxIter [20; 50]; maxDepth [3; 5]", "stepSize=0,1; seed=42; weightCol"),
    ],
    widths=[3.1, 3.4, 5.5, 3.0],
    align_center=False,
    font_size=8.8,
)
add_caption(doc, "Tabel 3. Spesifikasi empat model dan ruang tuning yang diuji")

add_heading(doc, "3.5  Evaluasi dan Lingkungan Eksperimen", 2)
add_body(
    doc,
    "Evaluasi menggunakan confusion matrix dan metrik accuracy, weighted precision, weighted recall, "
    "weighted F1, ROC-AUC, PR-AUC, precision positif, recall positif, specificity, dan F1 positif. "
    "PR-AUC dan recall positif menjadi metrik utama pemilihan model karena kelas readmisi minoritas; "
    "accuracy dilaporkan sebagai pelengkap. Eksperimen dijalankan pada Google Colab dengan Python "
    "3.13.18, PySpark 4.0.0, Java 17.0.21.1, 2 vCPU, RAM 12,67 GB, mode local[*], driver memory 4 GB, "
    "dan shuffle partition 8.",
)
add_body(
    doc,
    "Waktu tuning dilaporkan dari eksekusi pada notebook final. Pengukuran pemrosesan diulang tiga kali "
    "dan dilaporkan sebagai rata-rata +/- standar deviasi. Test set berisi 19.885 baris dan tidak "
    "digunakan selama tuning maupun pemilihan model.",
)

add_heading(doc, "3.6  Skenario Perbandingan Pemrosesan", 2)
add_body(
    doc,
    "Skenario A membandingkan format CSV dan Parquet untuk data latih yang sama. Masing-masing ditulis "
    "lalu diukur tiga kali pada operasi baca, count(), dan groupBy(label). Ukuran file juga dicatat. "
    "Skenario B membandingkan pandas + scikit-learn dan PySpark + MLlib dengan algoritma yang sama, "
    "yaitu Logistic Regression (regParam=0,01, elasticNetParam=0, maxIter=50, bobot kelas seimbang), "
    "pada subset data latih 10%, 25%, 50%, dan 100%.",
)
add_body(
    doc,
    "Setiap pengukuran Skenario B diulang tiga kali. Untuk pandas dicatat waktu konversi, fit, predict, "
    "dan total; untuk PySpark dicatat fit, predict, dan total. Pengukuran berhenti pada aksi yang "
    "didefinisikan (count, write, atau fit), bukan pada waktu idle Spark. Jumlah core, driver memory, "
    "partisi, dan shuffle partition dicatat untuk interpretasi overhead.",
)

# Bab IV
add_heading(doc, "BAB IV  HASIL DAN PEMBAHASAN", 1)
add_heading(doc, "4.1  Profiling dan Kualitas Data", 2)
add_body(
    doc,
    "Dataset awal memiliki 101.766 encounter dan 50 kolom. Tidak ditemukan duplikasi baris penuh "
    "maupun duplikasi encounter_id. Tiga baris memiliki gender tidak valid. Setelah kolom bermasalah "
    "dihapus dan validasi dijalankan, 2.426 baris dikarantina, sehingga tersisa 99.340 baris untuk "
    "pemodelan. Ringkasan pemeriksaan kualitas ditunjukkan pada Tabel 4.",
)
add_table(
    doc,
    ["Pemeriksaan", "Hasil", "Status"],
    [
        ("Jumlah baris awal", "101.766", "Lolos"),
        ("Jumlah kolom", "50", "Lolos"),
        ("Duplikat encounter_id", "0", "Lolos"),
        ("Gender tidak valid", "3", "Dikarantina"),
        ("Expired/hospice", "2.423", "Dikarantina"),
        ("Total dikarantina", "2.426", "Sesuai aturan"),
        ("Data siap model", "99.340", "Lolos"),
    ],
    widths=[6.0, 5.0, 4.0],
    font_size=9.5,
)
add_caption(doc, "Tabel 4. Ringkasan pemeriksaan kualitas dan pembersihan data")

add_heading(doc, "4.2  Analisis Data Eksploratif", 2)
add_body(
    doc,
    "Gambar 2 menunjukkan distribusi status readmisi dan proporsi missing values. Kelas <30 hari "
    "mencakup 11.357 encounter (11,2%), sedangkan >30 hari 35.545 (34,9%) dan NO 54.864 (53,9%). "
    "Ketidakseimbangan ini menjadi konteks utama interpretasi metrik. Missing values terkonsentrasi "
    "pada weight (96,86%), medical_specialty (49,08%), dan payer_code (39,56%); ketiganya dihapus "
    "karena sulit diimputasi tanpa asumsi kuat.",
)
add_figure(doc, "eda_01_02.png", 6.0, "Gambar 2. Distribusi status readmisi dan proporsi missing values")
add_body(
    doc,
    "Gambar 3 menunjukkan tingkat readmisi menurut kelompok usia dan distribusi lama rawat inap. "
    "Kelompok usia 70-80 memiliki jumlah encounter terbesar (26.068) dengan tingkat readmisi 11,77%, "
    "sedangkan kelompok 80-90 memiliki tingkat 12,08%. Lama rawat inap didominasi 1-4 hari (62,02%) "
    "dengan median 4 hari, sehingga sebagian besar encounter berada pada durasi pendek.",
)
add_figure(doc, "eda_03_04.png", 6.0, "Gambar 3. Tingkat readmisi per kelompok usia dan distribusi lama rawat inap")

add_heading(doc, "4.3  Perbandingan Empat Model", 2)
add_body(
    doc,
    "Tabel 5 merangkum performa keempat model pada test set yang sama. Berdasarkan metrik utama "
    "PR-AUC, Gradient-Boosted Trees memperoleh nilai tertinggi (21,78%), diikuti Logistic Regression "
    "(21,56%), Random Forest (20,49%), dan Decision Tree (13,18%). Perbedaan GBT dan LR hanya 0,21 "
    "poin persentase, sehingga keduanya dapat dikatakan setara secara praktis; LR unggul pada accuracy "
    "(67,39%) dan ROC-AUC (66,37%), sedangkan GBT unggul tipis pada PR-AUC.",
)
add_table(
    doc,
    ["Model", "Accuracy", "ROC-AUC", "PR-AUC", "Recall+", "F1+", "Specificity", "Tuning (detik)"],
    [
        (MODEL_LABEL[name], pv(MODELS[name]["accuracy"]), pv(MODELS[name]["roc_auc"]),
         pv(MODELS[name]["pr_auc"]), pv(MODELS[name]["recall_positive"]),
         pv(MODELS[name]["f1_positive"]), pv(MODELS[name]["specificity"]),
         sec(MODELS[name]["tuning_time_sec"], 1))
        for name in ["GBTClassifier", "LogisticRegression", "RandomForestClassifier", "DecisionTreeClassifier"]
    ],
    widths=[3.25, 1.7, 1.7, 1.7, 1.7, 1.6, 1.9, 1.9],
    align_center=True,
    font_size=8.3,
)
add_caption(doc, "Tabel 5. Hasil keempat model pada test set (19.885 baris)")
add_figure(doc, "uas_model_comparison.png", 6.2, "Gambar 4. Perbandingan PR-AUC, ROC-AUC, recall positif, F1 positif, dan accuracy")
add_body(
    doc,
    "Waktu tuning tertinggi terjadi pada Random Forest (187,1 detik) dan GBT (174,2 detik), diikuti "
    "Decision Tree (85,6 detik) dan Logistic Regression (82,4 detik). Model tree membutuhkan waktu "
    "lebih lama karena harus membangun banyak split dan pohon; Logistic Regression tetap paling murah "
    "dan sekaligus kompetitif pada metrik utama.",
)

add_heading(doc, "4.4  Analisis Kesalahan dan Perbandingan dengan Baseline", 2)
add_body(
    doc,
    "Tabel 6 memperlihatkan confusion matrix serta precision, recall, dan specificity kelas positif. "
    "Baseline UTS tanpa class weighting hanya menemukan 42 dari 2.262 readmisi (recall 1,86%) dan "
    "menghasilkan 43 false positive. Setelah class weighting, keempat model menangkap jauh lebih banyak "
    "readmisi: LR 1.224 TP, DT 1.351 TP, RF 1.273 TP, dan GBT 1.268 TP. Konsekuensinya, false positive "
    "naik menjadi 5.447-7.093 dan specificity turun dari 99,76% menjadi 59,75-69,09%.",
)
add_table(
    doc,
    ["Model", "TP", "FP", "FN", "TN", "Precision+", "Recall+", "Specificity"],
    [
        ("LR baseline UTS", fmt_int(M["tp"]), fmt_int(M["fp"]), fmt_int(M["fn"]), fmt_int(M["tn"]),
         pv(M["precision_positive"]), pv(M["recall_positive"]), pv(M["specificity"])),
        (MODEL_LABEL["LogisticRegression"], fmt_int(LR["tp"]), fmt_int(LR["fp"]), fmt_int(LR["fn"]),
         fmt_int(LR["tn"]), pv(LR["precision_positive"]), pv(LR["recall_positive"]), pv(LR["specificity"])),
        (MODEL_LABEL["DecisionTreeClassifier"], fmt_int(DT["tp"]), fmt_int(DT["fp"]), fmt_int(DT["fn"]),
         fmt_int(DT["tn"]), pv(DT["precision_positive"]), pv(DT["recall_positive"]), pv(DT["specificity"])),
        (MODEL_LABEL["RandomForestClassifier"], fmt_int(RF["tp"]), fmt_int(RF["fp"]), fmt_int(RF["fn"]),
         fmt_int(RF["tn"]), pv(RF["precision_positive"]), pv(RF["recall_positive"]), pv(RF["specificity"])),
        (MODEL_LABEL["GBTClassifier"], fmt_int(GBT["tp"]), fmt_int(GBT["fp"]), fmt_int(GBT["fn"]),
         fmt_int(GBT["tn"]), pv(GBT["precision_positive"]), pv(GBT["recall_positive"]), pv(GBT["specificity"])),
    ],
    widths=[3.4, 1.25, 1.25, 1.25, 1.35, 1.8, 1.7, 2.0],
    align_center=True,
    font_size=8.4,
)
add_caption(doc, "Tabel 6. Confusion matrix dan metrik kelas positif per model")
add_body(
    doc,
    "Peningkatan recall positif disertai penurunan precision positif dari 49,41% (baseline) menjadi "
    "16,00-18,35%. Artinya, model berhasil menangkap lebih banyak pasien berisiko, tetapi dengan "
    "biaya lebih banyak alarm palsu. Decision Tree memiliki recall tertinggi (59,73%), namun PR-AUC "
    "terendah (13,18%), sehingga tidak tepat dijadikan model utama. Random Forest memiliki F1 positif "
    "tertinggi (27,63%), sedangkan GBT dan LR memberikan keseimbangan terbaik antara PR-AUC dan recall.",
)

add_heading(doc, "4.5  Feature Importance dan Interpretasi", 2)
add_body(
    doc,
    "Feature importance model berbasis pohon menunjukkan konsistensi antar-model. Tabel 7 memuat "
    "sepuluh fitur teratas GBT setelah indeks one-hot dipetakan kembali ke nama fitur. Riwayat rawat "
    "inap (number_inpatient) merupakan fitur terkuat (10,16%), diikuti jumlah prosedur laboratorium, "
    "jumlah obat, lama rawat inap, dan kelompok usia. Discharge disposition juga muncul di peringkat "
    "atas, menunjukkan bahwa kondisi saat pulang berhubungan dengan risiko readmisi.",
)
importance = pd.read_csv(TABLE_DIR / "uas_feature_importance_GBTClassifier_named.csv").head(10)
add_table(
    doc,
    ["Peringkat", "Fitur", "Importance", "Jenis"],
    [
        (str(i + 1), row["feature_label"], f"{row['importance']:.2f}".replace(".", ","),
         "Numerik" if row["feature_type"] == "numeric" else "One-hot")
        for i, row in importance.iterrows()
    ],
    widths=[2.0, 7.5, 2.7, 2.8],
    align_center=True,
    font_size=8.8,
)
add_caption(doc, "Tabel 7. Sepuluh fitur paling berpengaruh pada GBT")
add_figure(doc, "uas_feature_importance_GBT.png", 6.0, "Gambar 5. Sepuluh fitur paling berpengaruh pada Gradient-Boosted Trees")
add_body(
    doc,
    "Feature importance ini menggambarkan kontribusi fitur terhadap model, bukan hubungan kausal. "
    "Fit numerik mendominasi, tetapi fitur kategorikal seperti discharge_disposition_id dan kelompok "
    "diagnosis tetap memberi kontribusi. Pemetaan nama fitur diperlukan karena indeks one-hot tidak "
    "dapat langsung dibaca sebagai nama kolom; tanpa pemetaan, interpretasi fitur dapat menyesatkan.",
)

add_heading(doc, "4.6  Perbandingan Pemrosesan", 2)
add_body(
    doc,
    "Skenario A membandingkan CSV dan Parquet untuk operasi baca, count(), dan groupBy(label). Tabel 8 "
    "menunjukkan bahwa Parquet hanya berukuran 1,35 MB, sekitar 9,1 kali lebih kecil dari CSV 12,24 MB. "
    "Waktu rata-rata baca dan agregasi Parquet 0,300 detik, sekitar 4,2 kali lebih cepat daripada CSV "
    "yang membutuhkan 1,250 detik. Parquet juga lebih stabil dengan standar deviasi 0,037 detik "
    "dibanding CSV 0,391 detik.",
)
add_table(
    doc,
    ["Format", "Ukuran file (MB)", "Waktu (detik)", "Std dev (detik)"],
    [
        ("CSV", sec(CP["csv"]["file_size_mb"]), sec(CP["csv"]["mean_sec"], 3), sec(CP["csv"]["std_sec"], 3)),
        ("Parquet", sec(CP["parquet"]["file_size_mb"]), sec(CP["parquet"]["mean_sec"], 3), sec(CP["parquet"]["std_sec"], 3)),
    ],
    widths=[2.5, 3.4, 3.2, 3.2],
    align_center=True,
    font_size=9.2,
)
add_caption(doc, "Tabel 8. Perbandingan CSV dan Parquet pada data latih 79.455 baris")
add_figure(doc, "uas_processing_csv_parquet.png", 6.0, "Gambar 6. Perbandingan ukuran file dan waktu baca CSV versus Parquet")
add_body(
    doc,
    "Skenario B membandingkan pandas + scikit-learn dan PySpark + MLlib dengan Logistic Regression "
    "pada empat subset. Tabel 9 menunjukkan pandas lebih cepat pada semua ukuran data. Pada 10% data, "
    "pandas membutuhkan 1,004 detik sedangkan PySpark 8,213 detik (sekitar 8,2 kali lebih lama). "
    "Selisih mengecil pada 100% data: pandas 5,766 detik dan PySpark 15,530 detik (sekitar 2,7 kali "
    "lebih lama).",
)
rows_ps = []
for label, data in PS_BY.items():
    for fw in ["pandas+sklearn", "PySpark+MLlib"]:
        r = data[fw]
        rows_ps.append((
            label, fmt_int(r["train_rows"]), fw,
            sec(r["fit_mean_sec"], 3), sec(r["predict_mean_sec"], 3),
            f"{sec(r['total_mean_sec'])} ± {sec(r['total_std_sec'])}",
        ))
add_table(
    doc,
    ["Subset", "Baris train", "Framework", "Fit (detik)", "Predict (detik)", "Total (mean ± std)"],
    rows_ps,
    widths=[1.5, 2.2, 2.9, 2.1, 2.3, 3.2],
    align_center=True,
    font_size=8.6,
)
add_caption(doc, "Tabel 9. Perbandingan pandas + scikit-learn dan PySpark + MLlib")
add_figure(doc, "uas_processing_pandas_spark.png", 6.0, "Gambar 7. Waktu total pandas + scikit-learn versus PySpark + MLlib per subset")
add_body(
    doc,
    "Keunggulan pandas berasal dari overhead PySpark yang besar pada data kecil. Pada 10% data, fit "
    "PySpark membutuhkan 7,64 detik dan predict 0,57 detik, sedangkan pandas hanya 0,35 dan 0,29 detik. "
    "Pada 100% data, fit PySpark 14,96 detik dan predict 0,57 detik, sedangkan pandas 3,03 dan 0,25 "
    "detik. Semakin besar data, semakin kecil rasio selisih karena overhead JVM dan scheduling semakin "
    "teramortisasi; namun pada 79.455 baris dan 2 vCPU, pandas tetap lebih cepat.",
)

add_heading(doc, "4.7  Pembahasan", 2)
add_body(
    doc,
    "Hasil utama penelitian ini adalah tidak adanya satu model yang dominan di semua metrik. GBT "
    "unggul tipis pada PR-AUC, LR unggul pada accuracy dan ROC-AUC, RF unggul pada F1 positif, dan DT "
    "unggul pada recall positif tetapi memiliki PR-AUC terendah. Perbedaan GBT dan LR pada PR-AUC "
    "hanya 0,21 poin persentase, sehingga klaim bahwa satu model lebih baik dari yang lain memerlukan "
    "uji berulang atau validasi silang tambahan. Untuk penggunaan klinis, pilihan model harus mengikuti "
    "biaya kesalahan: jika false negative lebih mahal, recall tinggi dan threshold lebih rendah dapat "
    "dipertimbangkan; jika sumber daya intervensi terbatas, precision dan specificity lebih penting.",
)
add_body(
    doc,
    "Dibandingkan baseline UTS, class weighting berhasil meningkatkan recall positif dari 1,86% "
    "menjadi 54,11-59,73%, tetapi disertai kenaikan false positive yang sangat besar. PR-AUC hampir "
    "tidak berubah (21,68% baseline; 21,56% LR; 21,78% GBT). Pola ini menunjukkan bahwa bobot kelas "
    "mengubah trade-off keputusan, tetapi belum memperbaiki kualitas pemeringkatan risiko secara "
    "substansial. Diperlukan perbaikan fitur, kalibrasi probabilitas, dan pemilihan threshold.",
)
add_body(
    doc,
    "Perbandingan pemrosesan menunjukkan Parquet lebih efisien daripada CSV untuk penyimpanan dan "
    "pembacaan berulang. Sebaliknya, PySpark belum menunjukkan keunggulan pada skala data ini karena "
    "overhead JVM, scheduling, dan parallelism terbatas pada 2 vCPU. Temuan ini bukan berarti Spark "
    "tidak berguna; pada data jauh lebih besar atau klaster multi-node, biaya overhead dapat "
    "teramortisasi dan keunggulan paralelisme baru terlihat. Untuk proyek ini, pandas lebih efisien "
    "untuk eksperimen berulang berskala kecil, sedangkan PySpark tetap penting untuk pipeline data "
    "terdistribusi dan konsistensi dengan tahap sebelumnya.",
)

add_heading(doc, "4.8  Kendala dan Keterbatasan", 2)
add_bullet(doc, "Test set hanya dievaluasi sekali per model; belum ada validasi silang berulang untuk menguji signifikansi selisih antar-model.")
add_bullet(doc, "Threshold klasifikasi tetap 0,5; threshold tuning dan kalibrasi probabilitas belum dilakukan.")
add_bullet(doc, "Ruang tuning dibatasi empat kombinasi per model karena batas waktu; hasil belum tentu optimal.")
add_bullet(doc, "Dataset berasal dari satu sistem rumah sakit di Amerika Serikat periode 1999-2008; validitas eksternal terbatas.")
add_bullet(doc, "Eksperimen berjalan pada Google Colab dengan 2 vCPU dan RAM 12,67 GB, bukan klaster Spark multi-node.")
add_bullet(doc, "Feature importance pohon tidak menunjukkan arah hubungan dan bukan klaim kausal.")

# Bab V
add_heading(doc, "BAB V  KESIMPULAN", 1)
add_body(
    doc,
    "Penelitian ini membandingkan Logistic Regression, Decision Tree, Random Forest, dan "
    "Gradient-Boosted Trees pada dataset Diabetes 130-US Hospitals dengan pipeline PySpark dan "
    "pembagian data patient-level. GBT memperoleh PR-AUC tertinggi (21,78%), sedangkan Logistic "
    "Regression unggul pada accuracy (67,39%) dan ROC-AUC (66,37%). Class weighting meningkatkan "
    "recall positif dari 1,86% pada baseline UTS menjadi 54,11-59,73%, tetapi menurunkan precision "
    "dan specificity akibat kenaikan false positive. PR-AUC relatif tidak berubah, sehingga perbaikan "
    "pemeringkatan risiko masih memerlukan rekayasa fitur, tuning threshold, dan validasi tambahan.",
)
add_body(
    doc,
    "Parquet terbukti lebih efisien daripada CSV, yaitu 9,1 kali lebih kecil dan 4,2 kali lebih cepat "
    "dibaca. Pada skala 79.455 baris dan 2 vCPU, pandas + scikit-learn 2,7 kali lebih cepat daripada "
    "PySpark + MLlib karena overhead Spark. Pemilihan model dan alat perlu mempertimbangkan metrik "
    "kelas minoritas, skala data, dan biaya komputasi; hasil ini memberikan dasar yang transparan "
    "untuk pengembangan berikutnya.",
)

# References
doc.add_page_break()
add_heading(doc, "DAFTAR PUSTAKA", 1)
refs = [
    "Dritsas, E., & Trigka, M. (2025). Applying machine learning on big data with Apache Spark. IEEE Access, 13, 53377-53393. https://doi.org/10.1109/ACCESS.2025.3552042",
    "Emi-Johnson, O. G., & Nkrumah, K. J. (2025). Predicting 30-day hospital readmission in patients with diabetes using machine learning on electronic health record data. Cureus. https://doi.org/10.7759/cureus.82437",
    "Jharbade, N. K., & Mathur, H. (2026). Class imbalance in diabetic readmission prediction: Hierarchical SMOTE-GAN synthesis with stacking ensemble and dynamic cost-sensitive learning. International Journal of Computers and Applications, 48(8), 637-651. https://doi.org/10.1080/1206212X.2026.2709589",
    "Liu, V. B., Sue, L. Y., & Wu, Y. (2024). Comparison of machine learning models for predicting 30-day readmission rates for patients with diabetes. Journal of Medical Artificial Intelligence, 7, 23. https://doi.org/10.21037/jmai-24-70",
    "Mishra, V., Tanniru, M. R., & Sreedharan, J. (2025). Prediction of 30-day readmission in diabetes management using machine learning. Computers in Biology and Medicine, 195, 110616. https://doi.org/10.1016/j.compbiomed.2025.110616",
    "UCI Machine Learning Repository. (2014). Diabetes 130-US hospitals for years 1999-2008 [Data set]. https://doi.org/10.24432/C5230J",
]
for ref in refs:
    p = doc.add_paragraph()
    polish_paragraph(p, space_after=6, line=1.15, align=WD_ALIGN_PARAGRAPH.LEFT)
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.first_line_indent = Cm(-1.0)
    r = p.add_run(ref)
    set_run_font(r, 12)

add_heading(doc, "PERNYATAAN PENGGUNAAN AI", 1)
add_body(
    doc,
    "Penulisan laporan ini dibantu oleh alat AI untuk penyusunan draf, perapian bahasa, dan pembuatan "
    "kode pipeline. Seluruh kode dijalankan pada data yang tersedia, dan angka hasil dilaporkan sesuai "
    "keluaran eksperimen. Anggota kelompok bertanggung jawab memverifikasi isi, interpretasi, dan "
    "kesesuaian laporan dengan ketentuan mata kuliah.",
)

# Lampiran
doc.add_page_break()
add_heading(doc, "LAMPIRAN  KONTRIBUSI ANGGOTA DAN REPOSITORI", 1)
add_body(
    doc,
    "Tabel berikut merangkum pembagian kontribusi anggota kelompok dalam penyusunan proyek UAS. "
    "Pembagian ini disusun berdasarkan keterlibatan pada seluruh tahap, mulai dari pengolahan data, "
    "eksperimen model, benchmark pemrosesan, hingga penyusunan laporan dan slide presentasi.",
)
add_table(
    doc,
    ["No", "Nama", "NIM", "Kontribusi utama", "Bobot"],
    [
        ("1", "Alsya Arisca Putri", "240705067", "Koordinasi, pipeline data, eksperimen model, integrasi laporan", "25%"),
        ("2", "Salsabila Asy Syifa", "240706035", "Eksplorasi dan validasi data, penyusunan Bab I-II, dokumentasi", "25%"),
        ("3", "Dayan Fhuri", "240705121", "Tuning dan evaluasi model, error analysis, pemetaan feature importance", "25%"),
        ("4", "Nazwa Salsabila", "240705139", "Benchmark pemrosesan, visualisasi, penyusunan slide dan presentasi", "25%"),
    ],
    widths=[0.9, 3.3, 2.0, 8.3, 1.5],
    align_center=False,
    font_size=9.2,
)
add_caption(doc, "Tabel 10. Kontribusi anggota kelompok UAS")
add_body(
    doc,
    "Repositori kode dan hasil proyek tersedia pada tautan berikut: "
    "https://github.com/alsyaarscptr/BD2026_U1_Kel02_UAS",
)

for table in doc.tables:
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        cantSplit = OxmlElement("w:cantSplit")
        trPr.append(cantSplit)
    header_tr = table.rows[0]._tr
    header_trPr = header_tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    header_trPr.append(tblHeader)

doc.save(OUT)
print(OUT)
