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
OUT = REPORT_DIR / "BD2026_U1_Kel02_UTS_Laporan.docx"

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
hr = hp.add_run("Laporan UTS Big Data | Prediksi Readmisi Diabetes 30 Hari")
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
r = p.add_run("LAPORAN UJIAN TENGAH SEMESTER")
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
r = p.add_run("Baseline Logistic Regression dan Pipeline PySpark")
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
r = p.add_run("9 Desember 2026")
set_run_font(r, 11)

doc.add_page_break()

# Abstract
add_heading(doc, "ABSTRAK", 1)
add_body(
    doc,
    "Readmisi rumah sakit dalam 30 hari merupakan indikator mutu layanan sekaligus sumber biaya "
    "yang signifikan. Pasien diabetes termasuk kelompok berisiko tinggi sehingga model prediktif "
    "yang transparan dan dapat diskalakan diperlukan. Penelitian ini membangun pipeline PySpark "
    "berlapis Bronze, Silver, Gold, dan Quarantine pada dataset publik Diabetes 130-US Hospitals "
    "(101.766 encounter, 50 kolom). Setelah pembersihan, 99.340 encounter digunakan dengan "
    "pembagian patient-level 80/20 untuk mencegah kebocoran informasi antar-encounter pasien yang sama. "
    "Baseline Logistic Regression dilatih dengan 40 fitur (9 numerik dan 31 kategorikal) menggunakan "
    "StringIndexer, OneHotEncoder, StandardScaler, dan PySpark MLlib. Hasil menunjukkan accuracy "
    f"{pct('accuracy')}%, F1 weighted {pct('f1_weighted')}%, ROC-AUC {pct('roc_auc')}%, dan PR-AUC "
    f"{pct('pr_auc')}%. Namun recall kelas readmisi hanya {pct('recall_positive')}% dan F1 kelas "
    f"positif {pct_value(F1_POS)}%, sehingga accuracy tinggi tidak mencerminkan kemampuan "
    "deteksi kelompok minoritas. Temuan ini menegaskan pentingnya metrik berbasis kelas positif, "
    "penanganan ketidakseimbangan, dan evaluasi patient-level pada pengembangan Decision Tree, "
    "Random Forest, dan GBT untuk tahap UAS.",
)
p = doc.add_paragraph()
polish_paragraph(p, space_after=8)
r = p.add_run("Kata kunci: ")
set_run_font(r, 12, bold=True)
r = p.add_run("readmisi diabetes, PySpark, klasifikasi tidak seimbang, baseline, patient-level split")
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
    "Laporan ini memposisikan diri sebagai studi baseline untuk proyek UTS. Fokusnya bukan mengejar "
    "model terbaik, melainkan membangun pipeline yang benar, mengevaluasi Logistic Regression secara "
    "jujur pada pembagian data patient-level, dan menyiapkan fondasi perbandingan empat algoritma pada "
    "tahap UAS. Dengan cara ini, hasil baseline dapat menjadi pembanding yang adil ketika Decision Tree, "
    "Random Forest, dan Gradient-Boosted Trees diuji pada tahap berikutnya.",
)
add_heading(doc, "1.2  Rumusan Masalah", 2)
add_bullet(doc, "Bagaimana karakteristik dan kualitas dataset readmisi diabetes yang digunakan?")
add_bullet(doc, "Bagaimana performa baseline Logistic Regression dengan PySpark MLlib pada pembagian data patient-level?")
add_bullet(doc, "Apa implikasi hasil baseline terhadap pengembangan model dan skenario pemrosesan pada tahap UAS?")
add_heading(doc, "1.3  Tujuan", 2)
add_bullet(doc, "Membangun pipeline PySpark berlapis untuk ingest, validasi, pembersihan, dan penyiapan fitur.")
add_bullet(doc, "Mengevaluasi baseline Logistic Regression menggunakan confusion matrix, accuracy, precision, recall, F1, ROC-AUC, dan PR-AUC.")
add_bullet(doc, "Menyusun baseline, keterbatasan, dan rencana eksperimen lanjutan yang dapat diuji pada tahap UAS.")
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
add_bullet(doc, "Tahap UTS hanya menguji baseline Logistic Regression tanpa hyperparameter tuning agresif.")
add_bullet(doc, "Eksperimen dijalankan pada satu mesin lokal, bukan klaster Spark multi-node.")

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

# Bab III
add_heading(doc, "BAB III  METODOLOGI", 1)
add_heading(doc, "3.1  Dataset dan Karakteristik 5V", 2)
add_body(
    doc,
    "Dataset yang digunakan adalah Diabetes 130-US Hospitals for Years 1999-2008 dari UCI Machine "
    "Learning Repository dengan DOI 10.24432/C5230J dan lisensi CC BY 4.0. Dataset berisi 101.766 "
    "encounter, 50 kolom, dan ukuran file sekitar 18,3 MB. Target awal terdiri atas tiga kategori "
    "(NO, >30, <30) dan dibinerkan menjadi label 1 untuk <30 hari dan label 0 untuk lainnya.",
)
add_table(
    doc,
    ["Dimensi 5V", "Karakteristik dataset"],
    [
        ("Volume", "101.766 baris x 50 kolom; 18,3 MB; cukup untuk simulasi pipeline lokal."),
        ("Velocity", "Data retrospektif statis; tidak ada streaming pada tahap UTS."),
        ("Variety", "Numerik, kategorikal, ID, tanggal, dan kode diagnosis ICD-9."),
        ("Veracity", "Missing values pada 7 kolom; weight 96,86%, medical_specialty 49,08%, payer_code 39,56%."),
        ("Value", "Sinyal untuk prediksi risiko readmisi dan evaluasi mutu layanan."),
    ],
    widths=[3.0, 12.0],
    align_center=False,
    font_size=9.5,
)
add_caption(doc, "Tabel 2. Karakteristik dataset dalam kerangka 5V")
add_body(
    doc,
    "Tabel 3 merangkum skema kolom kunci dan contoh nilai dari baris pertama. Skema lengkap 50 kolom "
    "dan lima baris contoh tersedia di reports/tables/schema.csv dan reports/tables/sample_rows.csv.",
)
add_table(
    doc,
    ["Kolom", "Tipe", "Contoh nilai", "Catatan"],
    [
        ("encounter_id", "int", "2278392", "ID encounter"),
        ("patient_nbr", "int", "8222157", "ID pasien; dasar split"),
        ("race", "string", "Caucasian", "Tidak dipakai fitur"),
        ("gender", "string", "Female", "Tidak dipakai fitur"),
        ("age", "string", "[0-10)", "Diturunkan menjadi age_numeric"),
        ("time_in_hospital", "int", "1", "Numerik"),
        ("num_lab_procedures", "int", "41", "Numerik"),
        ("num_medications", "int", "1", "Numerik"),
        ("number_inpatient", "int", "0", "Numerik"),
        ("admission_type_id", "int", "6", "Kategorikal"),
        ("discharge_disposition_id", "int", "25", "Kategorikal; validasi"),
        ("A1Cresult", "string", "? (missing)", "Kategorikal; missing"),
        ("diag_1", "string", "250.83", "ICD-9; dikelompokkan"),
        ("readmitted", "string", "NO", "Target; dibinerkan"),
    ],
    widths=[3.6, 1.8, 3.6, 6.0],
    align_center=False,
    font_size=8.5,
)
add_caption(doc, "Tabel 3. Skema kolom kunci dan contoh nilai dari baris pertama")

add_heading(doc, "3.2  Arsitektur Pipeline", 2)
add_body(
    doc,
    "Pipeline dibagi menjadi empat lapisan agar setiap perubahan dapat dilacak. Bronze menyimpan data "
    "mentah, Silver menyimpan data yang telah dibersihkan, Quarantine menyimpan baris yang tidak lolos "
    "validasi, dan Gold menyimpan data siap model. Pemisahan ini memudahkan audit dan reproduksi.",
)
add_figure(doc, "pipeline_diagram.png", 6.0, "Gambar 1. Arsitektur pipeline Bronze-Silver-Gold-Quarantine")
add_body(
    doc,
    "Gambar 1 merangkum alur dari data mentah hingga model. Bronze menyimpan CSV mentah beserta skema "
    "dan contoh baris; Silver membersihkan dan memvalidasi data; Quarantine menampung 2.426 baris yang "
    "tidak lolos aturan; Gold melakukan split patient-level dan menyiapkan fitur; Model melatih baseline "
    "Logistic Regression. Setiap perpindahan lapisan disimpan sebagai Parquet agar dapat diaudit.",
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
    "Fitur numerik yang dipakai adalah age_numeric (titik tengah kelompok usia), time_in_hospital, "
    "num_lab_procedures, num_procedures, num_medications, number_outpatient, number_emergency, "
    "number_inpatient, dan number_diagnoses. Fitur kategorikal mencakup admission_type_id, "
    "discharge_disposition_id, admission_source_id, max_glu_serum, A1Cresult, 21 kolom obat, change, "
    "diabetesMed, serta tiga kelompok diagnosis ICD-9. Totalnya 40 fitur sebelum one-hot encoding. "
    "Kolom race dan gender tidak dipakai sebagai fitur untuk mengurangi risiko bias; patient_nbr dan "
    "encounter_id hanya dipakai untuk identifikasi dan split.",
)
add_body(
    doc,
    "Kode diagnosis ICD-9 dikelompokkan menjadi diabetes (250.x), sirkulasi (390-459), pernapasan "
    "(460-519), pencernaan (520-579), genitourinari (580-629), muskuloskeletal (710-739), cedera "
    "(800-999), dan kategori lain. StringIndexer digunakan untuk mengubah kategori menjadi indeks, "
    "OneHotEncoder dengan dropLast=True menghindari kolinearitas, dan StandardScaler menstandarkan "
    "fitur numerik sebelum Logistic Regression.",
)
add_heading(doc, "3.4  Pembagian Data dan Baseline", 2)
add_body(
    doc,
    "Pembagian data dilakukan pada level patient_nbr, bukan encounter, menggunakan hash pasien dengan "
    "seed 42 dan pmod 100. Sekitar 80% pasien masuk train dan 20% masuk test. Cara ini mencegah "
    "encounter dari pasien yang sama muncul di kedua himpunan, yang dapat menggelembungkan performa "
    "secara tidak wajar. Baseline menggunakan Logistic Regression dengan maxIter=50, regParam=0,01, "
    "elasticNetParam=0, dan threshold default 0,5. Pelatihan dijalankan tiga kali untuk mengukur waktu.",
)
add_heading(doc, "3.5  Evaluasi dan Lingkungan Eksperimen", 2)
add_body(
    doc,
    "Evaluasi menggunakan confusion matrix dan metrik accuracy, weighted precision, weighted recall, "
    "weighted F1, ROC-AUC, PR-AUC, precision positif, recall positif, specificity, dan F1 positif. "
    "Waktu latih dilaporkan sebagai rata-rata +/- standar deviasi dari tiga run. Eksperimen dijalankan "
    f"pada {ENVIRONMENT} dengan Python {PYTHON_VERSION}, PySpark {PYSPARK_VERSION}, Java {JAVA_VERSION}, "
    f"{CORES} logical CPU, serta mode {SPARK_MASTER} dan driver memory 4 GB. Output pipeline disimpan "
    f"sebagai Parquet di {OUTPUT_LOCATION} agar dapat dipakai ulang.",
)
add_heading(doc, "3.6  Rencana Perbandingan Pemrosesan", 2)
add_body(
    doc,
    "Pada tahap UAS, perbandingan pemrosesan akan dijalankan dalam minimal dua skenario. Skenario "
    "pertama membandingkan format CSV dan Parquet untuk pembacaan serta agregasi yang sama. Skenario "
    "kedua membandingkan pandas + scikit-learn dan PySpark + MLlib untuk algoritma yang sama pada "
    "subset data 10%, 25%, 50%, dan 100%. Setiap pengukuran dijalankan sampai aksi (count, write, atau "
    "fit), diulang tiga kali, dan dilaporkan sebagai rata-rata +/- standar deviasi. Jumlah partisi, "
    "shuffle partition, jumlah core, dan memori dicatat karena memengaruhi waktu. Perbandingan ini "
    "menjadi bukti bahwa pemilihan alat didasarkan pada data, bukan asumsi.",
)

# Bab IV
add_heading(doc, "BAB IV  HASIL DAN PEMBAHASAN", 1)
add_heading(doc, "4.1  Profiling dan Kualitas Data", 2)
add_body(
    doc,
    "Dataset awal memiliki 101.766 encounter dan 50 kolom. Tidak ditemukan duplikasi baris penuh "
    "maupun duplikasi encounter_id. Tiga baris memiliki gender tidak valid. Setelah kolom bermasalah "
    "dihapus dan validasi dijalankan, 2.426 baris dikarantina, sehingga tersisa 99.340 baris untuk "
    "pemodelan. Dari jumlah tersebut, 79.455 baris masuk train (9.052 positif) dan 19.885 baris masuk "
    "test (2.262 positif). Proporsi kelas positif relatif seimbang antar-himpunan, yaitu 11,39% dan "
    "11,38%.",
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
    "sedangkan kelompok 80-90 memiliki tingkat 12,08%. Kelompok 20-30 memiliki tingkat tertinggi "
    "(14,24%), tetapi jumlahnya kecil (1.657) sehingga perlu dibaca hati-hati. Lama rawat inap "
    "didominasi 1-4 hari (62,02%) dengan median 4 hari, menunjukkan bahwa sebagian besar encounter "
    "berada pada durasi pendek.",
)
add_figure(doc, "eda_03_04.png", 6.0, "Gambar 3. Tingkat readmisi per kelompok usia dan distribusi lama rawat inap")

add_heading(doc, "4.3  Performa Baseline Logistic Regression", 2)
add_body(
    doc,
    f"Baseline Logistic Regression mencapai accuracy {pct('accuracy')}%, tetapi angka ini perlu "
    "dibandingkan dengan baseline trivial yang selalu memprediksi kelas negatif. Pada test, proporsi "
    f"kelas negatif adalah {pct_value(TRIVIAL_ACC)}%, sehingga selisih model terhadap baseline trivial "
    f"hanya sekitar {DIFF_PP} poin persentase. Dengan kata lain, "
    "accuracy tinggi hampir seluruhnya berasal dari kemampuan memprediksi kelas mayoritas, bukan dari "
    "deteksi readmisi.",
)
add_table(
    doc,
    ["Metrik", "Nilai", "Interpretasi singkat"],
    [
        ("Accuracy", f"{pct('accuracy')}%", f"Baseline semua-negatif: {pct_value(TRIVIAL_ACC)}%."),
        ("Precision weighted", f"{pct('precision_weighted')}%", "Didominasi kelas negatif."),
        ("Recall weighted", f"{pct('recall_weighted')}%", "Sama dengan accuracy pada kasus biner ini."),
        ("F1 weighted", f"{pct('f1_weighted')}%", "Tetap terlihat tinggi karena bobot kelas negatif."),
        ("ROC-AUC", f"{pct('roc_auc')}%", "Daya pisah kelas masih moderat/lemah."),
        ("PR-AUC", f"{pct('pr_auc')}%", f"Sekitar {PR_RATIO}x prevalensi positif ({pct('positive_rate_test')}%)."),
        ("Precision positif", f"{pct('precision_positive')}%", f"Dari {fmt_int(M['tp'] + M['fp'])} prediksi positif, {num('tp')} benar."),
        ("Recall positif", f"{pct('recall_positive')}%", f"Hanya {num('tp')} dari {fmt_int(M['tp'] + M['fn'])} readmisi yang tertangkap."),
        ("F1 positif", f"{pct_value(F1_POS)}%", "Menunjukkan ketidakseimbangan performa antarkelas."),
    ],
    widths=[3.8, 3.0, 8.2],
    align_center=False,
    font_size=9.2,
)
add_caption(doc, "Tabel 5. Metrik baseline Logistic Regression pada data test")
add_figure(doc, "result_05_06_roc.png", 6.0, "Gambar 4. Confusion matrix, kurva ROC, dan waktu latih baseline Logistic Regression")

add_heading(doc, "4.4  Pembahasan", 2)
add_body(
    doc,
    f"Confusion matrix memperjelas masalah utama: model hanya memprediksi {M['tp'] + M['fp']} dari "
    f"{num('test_rows')} encounter sebagai readmisi, dengan {num('tp')} true positive dan "
    f"{num('fp')} false positive. Kurva ROC pada Gambar 4 menunjukkan daya pisah yang moderat; "
    f"AUC {pct('roc_auc')}% belum cukup untuk skrining. Sebanyak {num('fn')} readmisi terlewat. Specificity sangat tinggi "
    f"({pct('specificity')}%), tetapi recall positif hanya {pct('recall_positive')}%. Pola ini khas "
    "untuk data tidak seimbang dengan threshold 0,5 dan model linear yang belum diberi bobot kelas. "
    "Accuracy dan F1 weighted tidak cukup untuk menilai kegunaan klinis karena keduanya ditarik oleh "
    "kelas mayoritas.",
)
add_body(
    doc,
    f"ROC-AUC {pct('roc_auc')}% dan PR-AUC {pct('pr_auc')}% menunjukkan bahwa sinyal prediktif ada, "
    "tetapi belum kuat. PR-AUC yang hanya sekitar dua kali prevalensi positif menandakan model belum "
    "memberikan peningkatan precision yang besar pada level recall yang berguna. Temuan ini konsisten "
    "dengan literatur yang menekankan penanganan ketidakseimbangan kelas (Jharbade & Mathur, 2026) dan "
    "pemilihan metrik yang sesuai untuk readmisi (Liu et al., 2024).",
)
add_body(
    doc,
    "Waktu latih tiga run adalah "
    + ", ".join(f"{fmt_sec(t)} detik" for t in M["train_time_runs_sec"])
    + f", dengan rata-rata {fmt_sec(M['train_time_mean_sec'])} +/- {fmt_sec(M['train_time_std_sec'])} "
    "detik. Run pertama lebih lambat karena pemanasan JVM dan inisialisasi pipeline; run berikutnya "
    "lebih stabil. Pada skala data ini, Spark local masih nyaman digunakan. Namun, hasil waktu belum "
    "dapat digunakan untuk menyimpulkan skalabilitas klaster karena tidak ada perbandingan jumlah "
    "partisi, jumlah core, atau ukuran data.",
)
add_heading(doc, "4.5  Kendala, Penanganan, dan Keterbatasan", 2)
add_bullet(doc, "Unduhan otomatis dataset dari URL UCI mengembalikan 404 saat dijalankan di Colab; penanganan: dataset diunggah ke Google Drive dan dibaca dari CSV lokal, sementara tautan sumber tetap dicantumkan.")
add_bullet(doc, "Mount Google Drive sempat timeout; penanganan: retry, verifikasi berkas, dan menjaga salinan lokal agar eksperimen tidak bergantung pada satu sesi.")
add_bullet(doc, "RAM 12,67 GB dan 2 logical CPU membatasi ukuran data; penanganan: pemilihan kolom, caching terbatas, Parquet, dan menghindari collect data besar.")
add_bullet(doc, "JVM warm-up membuat run pertama lebih lambat; penanganan: tiga run dan pelaporan rata-rata +/- standar deviasi, bukan satu pengukuran.")
add_bullet(doc, "Baseline belum memakai class weighting, threshold tuning, atau hyperparameter tuning.")
add_bullet(doc, "Validitas eksternal terbatas: data 130 rumah sakit AS periode 1999-2008 dan target biner.")
add_bullet(doc, f"Satu runtime {SPARK_MASTER}, belum multi-node; belum ada analisis biaya, kalibrasi, atau fairness.")
add_heading(doc, "4.6  Implikasi untuk Tahap UAS", 2)
add_body(
    doc,
    "Hasil baseline memberi arah yang jelas: model berikutnya harus dievaluasi dengan PR-AUC dan "
    "recall positif, bukan hanya accuracy. Pada tahap UAS, empat algoritma akan dibandingkan, yaitu "
    "Logistic Regression, Decision Tree, Random Forest, dan Gradient-Boosted Trees. Setiap model akan "
    "diuji dengan class weighting atau penyesuaian threshold, dan pemilihan model tidak hanya "
    "berdasarkan accuracy. Rencana perbandingan pemrosesan dijelaskan pada Subbab 3.6, mencakup CSV "
    "versus Parquet, pandas + scikit-learn versus PySpark + MLlib pada algoritma yang sama, subset "
    "10%-100%, serta pencatatan partisi. Setiap pengukuran diulang tiga kali dan dilaporkan sebagai "
    "rata-rata +/- standar deviasi.",
)

# Bab V
add_heading(doc, "BAB V  KESIMPULAN", 1)
add_body(
    doc,
    "Pipeline PySpark berhasil dibangun dan dijalankan pada dataset Diabetes 130-US Hospitals. "
    "Sebanyak 99.340 encounter siap model setelah pembersihan, dengan pembagian patient-level 80/20 "
    "yang mencegah kebocoran antar-encounter pasien. Baseline Logistic Regression memperoleh accuracy "
    f"{pct('accuracy')}%, tetapi recall positif hanya {pct('recall_positive')}% dan F1 positif "
    f"{pct_value(F1_POS)}%, sehingga accuracy tinggi tidak cukup untuk menyimpulkan kegunaan klinis.",
)
add_body(
    doc,
    "Temuan utama laporan ini adalah perlunya metrik kelas minoritas dan penanganan ketidakseimbangan "
    "pada tahap berikutnya. Baseline ini akan menjadi pembanding untuk Decision Tree, Random Forest, "
    "dan GBT pada UAS, sekaligus menjadi dasar evaluasi skenario pemrosesan dan skalabilitas.",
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

