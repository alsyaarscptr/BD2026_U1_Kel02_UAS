from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")
OUT_DIR = ROOT / "reports"
OUT = OUT_DIR / "BD2026_U1_Kel02_UAS_Naskah_Presentasi_10Menit.docx"

NAVY = RGBColor(0x0B, 0x1F, 0x3A)
TEAL = RGBColor(0x0F, 0x6E, 0x7A)
GRAY = RGBColor(0x55, 0x5F, 0x6D)


def set_font(run, size=11, bold=None, italic=None, color=None, name="Calibri"):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def para(doc, text, size=11, bold=False, italic=False, color=None, space_after=5, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.1
    r = p.add_run(text)
    set_font(r, size, bold=bold, italic=italic, color=color)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(9 if level == 1 else 6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    if level == 1:
        set_font(r, 13, bold=True, color=NAVY)
    else:
        set_font(r, 11.5, bold=True, color=TEAL)
    return p


def slide_para(doc, label, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.1
    r = p.add_run(label + "  ")
    set_font(r, 10.3, bold=True, color=TEAL)
    r = p.add_run(text)
    set_font(r, 10.8)
    return p


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def table(doc, headers, rows, widths, font_size=8.8, align_left_cols=()):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        set_font(r, font_size, bold=True, color=NAVY)
        shade(c, "D9EAF0")
    for row in rows:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i in align_left_cols else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(value))
            set_font(r, font_size)
    for row in t.rows:
        for i, width in enumerate(widths):
            row.cells[i].width = Cm(width)
    return t


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    set_font(r, 8.8, italic=True, color=GRAY)


def footer_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Naskah Presentasi UAS Big Data | Kelompok 02 | Halaman ")
    set_font(r, 8.5, color=GRAY)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r._r.addnext(fld)


doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(1.9)
sec.bottom_margin = Cm(1.9)
sec.left_margin = Cm(2.3)
sec.right_margin = Cm(2.1)
footer_number(sec)

style = doc.styles["Normal"]
style.font.name = "Calibri"
style._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
style.font.size = Pt(10.8)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(2)
r = p.add_run("NASKAH PRESENTASI UAS BIG DATA")
set_font(r, 15, bold=True, color=NAVY)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(2)
r = p.add_run("Perbandingan Empat Model dan Dua Skenario Pemrosesan\nuntuk Prediksi Readmisi Diabetes 30 Hari")
set_font(r, 11.8, bold=True, color=NAVY)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(5)
r = p.add_run("Kelompok 02  |  Kelas U1  |  Naskah ±10 menit; Q&A di luar durasi ini")
set_font(r, 10.2, color=TEAL)

table(
    doc,
    ["No", "Pembicara", "NIM", "Slide", "Waktu", "Fokus utama"],
    [
        ("1", "Alsya Arisca Putri", "240705067", "1-4", "2,5 menit", "Pembukaan, konteks, data & pipeline, metodologi model"),
        ("2", "Salsabila Asy Syifa", "240706035", "5-7", "2,5 menit", "Evaluasi, hasil 4 model, error analysis"),
        ("3", "Dayan Fhuri", "240705121", "8-10", "2,5 menit", "Feature importance, benchmark CSV/Parquet, pandas/Spark"),
        ("4", "Nazwa Salsabila", "240705139", "11-14", "2,5 menit", "Pembahasan, limitasi, kesimpulan, penutup"),
    ],
    widths=[0.9, 3.2, 1.8, 1.1, 1.5, 7.7],
    font_size=8.8,
    align_left_cols=(5,),
)
caption(doc, "Tabel 1. Pembagian pembicara dan alokasi waktu")
para(
    doc,
    "Naskah ini dipadatkan untuk durasi sekitar 10 menit dan ditulis sebagai kalimat yang bisa langsung diucapkan. Silakan sesuaikan dengan gaya bicara masing-masing.",
    size=9.8,
    italic=True,
    color=GRAY,
    space_after=3,
)

heading(doc, "PEMBICARA 1 - ALSYA ARISCA PUTRI (240705067)", 1)
para(doc, "Slide 1-4  |  Target: 2,5 menit", size=10, bold=True, color=TEAL, space_after=4, align=WD_ALIGN_PARAGRAPH.LEFT)

slide_para(
    doc,
    "Slide 1 - Pembukaan.",
    "Selamat pagi, Bapak/Ibu dan teman-teman. Kami dari Kelompok 02 Kelas U1 akan membahas prediksi readmisi diabetes dalam 30 hari. Kami membandingkan empat model machine learning dan dua skenario pemrosesan, yaitu CSV dengan Parquet, serta pandas dengan PySpark.",
)
slide_para(
    doc,
    "Slide 2 - Latar belakang.",
    "Topik ini penting karena readmisi berpengaruh pada mutu layanan dan biaya rumah sakit, dan pasien diabetes termasuk kelompok berisiko. Namun, readmisi hanya sekitar 11,2% dari data, jadi kelasnya tidak seimbang. Pada baseline UTS, accuracy 88,62%, tetapi recall positif hanya 1,86%; dari 2.262 readmisi, hanya 42 yang terdeteksi. Karena itu, kami ingin melihat apakah model yang lebih kompleks dan class weighting bisa meningkatkan deteksi.",
)
slide_para(
    doc,
    "Slide 3 - Data dan pipeline.",
    "Kami memakai dataset UCI Diabetes 130-US Hospitals, berisi 101.766 encounter dan 50 kolom dari 1999 sampai 2008. Setelah pipeline dan karantina, tersisa 99.340 baris. Data dibagi per pasien 80 banding 20 dengan seed 42: train 79.455 baris dengan 9.052 positif, test 19.885 baris dengan 2.262 positif. Ada 9 fitur numerik dan 31 kategorikal, yang setelah one-hot encoding menjadi 160 dimensi.",
)
slide_para(
    doc,
    "Slide 4 - Model dan tuning.",
    "Model yang dibandingkan adalah Logistic Regression, Decision Tree, Random Forest, dan Gradient-Boosted Trees. Kami memakai class weighting untuk menangani ketidakseimbangan, lalu tuning empat kombinasi per model dengan PR-AUC pada TrainValidationSplit 80 banding 20. Test set hanya dipakai sekali setelah model terpilih. Salsabila akan melanjutkan ke hasil evaluasi.",
)

heading(doc, "PEMBICARA 2 - SALSABILA ASY SYIFA (240706035)", 1)
para(doc, "Slide 5-7  |  Target: 2,5 menit", size=10, bold=True, color=TEAL, space_after=4, align=WD_ALIGN_PARAGRAPH.LEFT)

slide_para(
    doc,
    "Slide 5 - Evaluasi.",
    "Terima kasih, Alsya. Accuracy saja bisa menyesatkan karena kelas positifnya sedikit, jadi kami memakai PR-AUC dan recall positif sebagai metrik utama, didukung F1 positif, precision positif, specificity, ROC-AUC, dan confusion matrix. Evaluasi dijalankan di Colab dengan PySpark 4.0.0, Python 3.13.18, dan 2 vCPU.",
)
slide_para(
    doc,
    "Slide 6 - Hasil empat model.",
    "Hasilnya, PR-AUC tertinggi ada pada GBT, 21,78%, diikuti LR 21,56%, RF 20,49%, dan Decision Tree 13,18%. Selisih GBT dan LR hanya 0,21 poin persentase, jadi praktis setara. LR unggul di accuracy 67,39% dan ROC-AUC 66,37%, sedangkan GBT 66,13% dan 66,04%. Decision Tree punya recall tertinggi 59,73%, tetapi PR-AUC-nya paling rendah. Tidak ada model yang menang di semua metrik.",
)
slide_para(
    doc,
    "Slide 7 - Analisis kesalahan.",
    "Dibanding baseline UTS, perubahan terbesar ada pada trade-off. Baseline hanya menemukan 42 true positive dengan recall 1,86%, tetapi specificity 99,76%. Setelah class weighting, true positive naik menjadi 1.224 sampai 1.351, tetapi false positive melonjak ke 5.447 sampai 7.093. Precision positif turun dari 49,41% ke 16 sampai 18%, dan specificity turun ke 59,75 sampai 69,09%. PR-AUC hampir tetap, jadi yang berubah adalah trade-off, bukan kualitas ranking. Dayan akan menjelaskan fitur dan benchmark.",
)

heading(doc, "PEMBICARA 3 - DAYAN FHURI (240705121)", 1)
para(doc, "Slide 8-10  |  Target: 2,5 menit", size=10, bold=True, color=TEAL, space_after=4, align=WD_ALIGN_PARAGRAPH.LEFT)

slide_para(
    doc,
    "Slide 8 - Feature importance GBT.",
    "Terima kasih, Salsabila. Untuk feature importance GBT, indeks one-hot sudah kami petakan kembali ke nama fitur. Kontribusi terbesar berasal dari number_inpatient 10,16%, num_lab_procedures 7,10%, num_medications 6,48%, time_in_hospital 5,62%, age_numeric 4,73%, dan number_diagnoses 4,09%. Nilai ini menunjukkan kontribusi prediktif, bukan hubungan sebab-akibat.",
)
slide_para(
    doc,
    "Slide 9 - CSV dan Parquet.",
    "Pada benchmark CSV versus Parquet, kami memakai data train 79.455 baris dan tiga kali pengulangan. CSV berukuran 12,24 MB dengan waktu 1,250 detik, sedangkan Parquet 1,35 MB dan 0,300 detik. Parquet sekitar 9,1 kali lebih kecil dan 4,2 kali lebih cepat.",
)
slide_para(
    doc,
    "Slide 10 - pandas dan PySpark.",
    "Untuk pandas versus PySpark, kami menjalankan Logistic Regression yang sama pada subset 10%, 25%, 50%, dan 100% data. Di 10% data, pandas 1,00 detik dan PySpark 8,21 detik; di 100% data, pandas 5,77 detik dan PySpark 15,53 detik. pandas sekitar 2,7 kali lebih cepat karena overhead JVM, scheduling, dan parallelism yang terbatas di 2 vCPU. Spark tetap relevan untuk data yang lebih besar atau multi-node. Nazwa akan melanjutkan ke pembahasan.",
)

heading(doc, "PEMBICARA 4 - NAZWA SALSABILA (240705139)", 1)
para(doc, "Slide 11-14  |  Target: 2,5 menit", size=10, bold=True, color=TEAL, space_after=4, align=WD_ALIGN_PARAGRAPH.LEFT)

slide_para(
    doc,
    "Slide 11-12 - Pembahasan dan limitasi.",
    "Terima kasih, Dayan. Dari hasil tadi, tidak ada model yang dominan: GBT sedikit unggul di PR-AUC, sedangkan LR di accuracy dan ROC-AUC. Class weighting menaikkan recall, tetapi false positive juga naik. Parquet lebih efisien, pandas lebih cepat pada skala data ini, sedangkan Spark baru unggul pada skala lebih besar. Jadi pilihan model klinis bergantung pada biaya false negative versus false positive. Kami juga sadar penelitian ini terbatas: test hanya dievaluasi sekali, threshold 0,5, tuning empat kombinasi, dataset lama dan satu sistem, serta hanya 2 vCPU. Untuk pengembangan, kami menyarankan threshold tuning dan kalibrasi, validasi silang atau bootstrap, rekayasa fitur, uji Spark pada data lebih besar, dan validasi eksternal.",
)
slide_para(
    doc,
    "Slide 13 - Kesimpulan.",
    "Kesimpulannya, GBT memperoleh PR-AUC tertinggi 21,78%, sedangkan LR unggul di accuracy 67,39% dan ROC-AUC 66,37%. Class weighting menaikkan recall dari 1,86% menjadi 54,11 sampai 59,73%, tetapi false positive meningkat. Parquet 9,1 kali lebih kecil dan 4,2 kali lebih cepat, sementara pandas 2,7 kali lebih cepat dari Spark pada skala ini. Tidak ada model dominan; pemilihannya bergantung pada tujuan dan skala data.",
)
slide_para(
    doc,
    "Slide 14 - Penutup.",
    "Kami menggunakan dataset UCI Diabetes 130-US Hospitals dan referensi utama yang ada di slide. Kode dan hasil lengkap tersedia di github.com/alsyaarscptr/BD2026_U1_Kel02_UAS. Terima kasih, kami siap menerima pertanyaan.",
)

heading(doc, "CATATAN SINGKAT UNTUK Q&A", 1)
para(
    doc,
    "Kalau ada pertanyaan, Alsya menjawab bagian data, pipeline, dan tuning; Salsabila untuk metrik dan hasil; Dayan untuk feature importance dan benchmark; Nazwa untuk pembahasan dan kesimpulan. Jawaban singkatnya: GBT dipilih karena PR-AUC tertinggi meskipun selisihnya tipis; recall baseline rendah karena data tidak seimbang dan tanpa class weighting; false positive naik karena model digeser agar lebih sensitif; pandas lebih cepat karena overhead Spark besar di 2 vCPU; feature importance bukan sebab-akibat; dan SMOTE belum dipakai karena fokus kami adalah perbandingan empat model dengan class weighting.",
    space_after=4,
)

doc.save(OUT)
print(OUT)
