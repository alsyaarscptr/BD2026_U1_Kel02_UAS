from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")
OUT_DIR = ROOT / "reports"
OUT = OUT_DIR / "BD2026_U1_Kel02_UAS_Naskah_Presentasi.docx"
OUT_RINGKAS = OUT_DIR / "BD2026_U1_Kel02_UAS_Naskah_Presentasi_Ringkas.docx"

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
    p.paragraph_format.line_spacing = 1.12
    r = p.add_run(text)
    set_font(r, size, bold=bold, italic=italic, color=color)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    if level == 1:
        set_font(r, 13.5, bold=True, color=NAVY)
    else:
        set_font(r, 11.5, bold=True, color=TEAL)
    return p


def slide_para(doc, label, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(7)
    p.paragraph_format.line_spacing = 1.12
    r = p.add_run(label + "  ")
    set_font(r, 10.5, bold=True, color=TEAL)
    r = p.add_run(text)
    set_font(r, 11)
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
    p.paragraph_format.space_after = Pt(5)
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
sec.top_margin = Cm(2.0)
sec.bottom_margin = Cm(2.0)
sec.left_margin = Cm(2.4)
sec.right_margin = Cm(2.2)
footer_number(sec)

style = doc.styles["Normal"]
style.font.name = "Calibri"
style._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
style.font.size = Pt(11)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(2)
r = p.add_run("NASKAH PRESENTASI UAS BIG DATA")
set_font(r, 15.5, bold=True, color=NAVY)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(2)
r = p.add_run("Perbandingan Empat Model dan Dua Skenario Pemrosesan\nuntuk Prediksi Readmisi Diabetes 30 Hari")
set_font(r, 12, bold=True, color=NAVY)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(6)
r = p.add_run("Kelompok 02  |  Kelas U1  |  Durasi 15 menit + Q&A")
set_font(r, 10.5, color=TEAL)

table(
    doc,
    ["No", "Pembicara", "NIM", "Slide", "Waktu", "Fokus utama"],
    [
        ("1", "Alsya Arisca Putri", "240705067", "1-4", "4 menit", "Pembukaan, konteks, data & pipeline, metodologi model"),
        ("2", "Salsabila Asy Syifa", "240706035", "5-7", "4 menit", "Evaluasi, hasil 4 model, error analysis"),
        ("3", "Dayan Fhuri", "240705121", "8-10", "3,5 menit", "Feature importance, benchmark CSV/Parquet, pandas/Spark"),
        ("4", "Nazwa Salsabila", "240705139", "11-14", "3,5 menit", "Pembahasan, limitasi, kesimpulan, penutup"),
    ],
    widths=[0.9, 3.2, 1.8, 1.1, 1.5, 7.7],
    font_size=8.8,
    align_left_cols=(5,),
)
caption(doc, "Tabel 1. Pembagian pembicara dan alokasi waktu")
para(
    doc,
    "Naskah ini ditulis sebagai kalimat yang bisa langsung diucapkan dengan bahasa sendiri. Waktu di tabel adalah target; kalau perlu lebih cepat, cukup ringkas bagian contoh tanpa menghilangkan angka utama.",
    size=10,
    italic=True,
    color=GRAY,
    space_after=4,
)

heading(doc, "PEMBICARA 1 - ALSYA ARISCA PUTRI (240705067)", 1)
para(doc, "Slide 1-4  |  Target: 4 menit", size=10.3, bold=True, color=TEAL, space_after=5, align=WD_ALIGN_PARAGRAPH.LEFT)

slide_para(
    doc,
    "Slide 1 - Pembukaan.",
    "Selamat pagi, Bapak/Ibu dan teman-teman. Kami dari Kelompok 02 Kelas U1 akan mempresentasikan UAS Big Data tentang prediksi readmisi diabetes dalam 30 hari. Dalam presentasi ini, kami membandingkan empat model machine learning dan dua skenario pemrosesan data, yaitu CSV dengan Parquet, serta pandas dengan PySpark.",
)
slide_para(
    doc,
    "Slide 2 - Latar belakang.",
    "Kami memilih topik ini karena readmisi 30 hari penting untuk mutu layanan dan biaya rumah sakit, dan pasien diabetes termasuk kelompok yang berisiko tinggi. Namun, jumlah readmisi di data hanya sekitar 11,2% dari encounter, jadi kelasnya tidak seimbang. Pada baseline UTS, accuracy memang mencapai 88,62%, tetapi recall positifnya hanya 1,86%, artinya dari 2.262 readmisi hanya 42 yang berhasil terdeteksi. Karena itu, di UAS ini kami ingin melihat apakah model yang lebih kompleks dan class weighting bisa meningkatkan deteksi tersebut.",
)
slide_para(
    doc,
    "Slide 3 - Data dan pipeline.",
    "Data yang kami gunakan adalah dataset UCI Diabetes 130-US Hospitals, berisi 101.766 encounter dengan 50 kolom dari periode 1999 sampai 2008. Data melewati pipeline Bronze-Silver-Gold-Quarantine; sebanyak 2.426 baris dikarantina dan 99.340 baris siap dipakai untuk model. Kami membagi data berdasarkan pasien dengan rasio 80 banding 20 dan seed 42, sehingga data train berisi 79.455 baris dengan 9.052 positif, sedangkan data test 19.885 baris dengan 2.262 positif. Fiturnya terdiri dari 9 kolom numerik dan 31 kategorikal, lalu setelah one-hot encoding menjadi 160 dimensi.",
)
slide_para(
    doc,
    "Slide 4 - Model dan tuning.",
    "Empat model yang kami bandingkan adalah Logistic Regression, Decision Tree, Random Forest, dan Gradient-Boosted Trees. Untuk menangani ketidakseimbangan kelas, kami memakai class weighting. Setiap model kami tuning dengan empat kombinasi menggunakan TrainValidationSplit 80 banding 20 dan metrik PR-AUC, lalu test set baru dipakai sekali setelah model terpilih. Selanjutnya, Salsabila akan menyampaikan hasil evaluasinya.",
)

heading(doc, "PEMBICARA 2 - SALSABILA ASY SYIFA (240706035)", 1)
para(doc, "Slide 5-7  |  Target: 4 menit", size=10.3, bold=True, color=TEAL, space_after=5, align=WD_ALIGN_PARAGRAPH.LEFT)

slide_para(
    doc,
    "Slide 5 - Evaluasi dan lingkungan.",
    "Terima kasih, Alsya. Sebelum melihat hasil, saya jelaskan dulu cara kami menilai model. Accuracy saja bisa menyesatkan karena kelas positifnya minoritas, sehingga model yang selalu menebak tidak readmisi pun terlihat tinggi. Karena itu, metrik utama kami adalah PR-AUC dan recall positif, lalu dilengkapi dengan F1 positif, precision positif, specificity, ROC-AUC, dan confusion matrix. Evaluasi ini kami jalankan di Google Colab dengan PySpark 4.0.0, Python 3.13.18, dan 2 vCPU.",
)
slide_para(
    doc,
    "Slide 6 - Hasil empat model.",
    "Pada test set, PR-AUC tertinggi diperoleh GBT sebesar 21,78%, diikuti LR 21,56%, RF 20,49%, dan Decision Tree 13,18%. Selisih GBT dan LR hanya 0,21 poin persentase, jadi praktis setara. LR unggul di accuracy 67,39% dan ROC-AUC 66,37%, sedangkan GBT 66,13% dan 66,04%. Decision Tree punya recall tertinggi 59,73%, tetapi PR-AUC-nya paling rendah. Jadi, tidak ada model yang unggul di semua metrik.",
)
slide_para(
    doc,
    "Slide 7 - Analisis kesalahan.",
    "Kalau dibandingkan dengan baseline UTS, perubahan terbesarnya ada pada trade-off. Baseline hanya menemukan 42 true positive dengan recall 1,86%, tetapi specificity-nya 99,76%. Setelah class weighting, true positive naik menjadi sekitar 1.224 sampai 1.351, tetapi false positive ikut melonjak menjadi 5.447 sampai 7.093. Akibatnya, precision positif turun dari 49,41% menjadi sekitar 16 sampai 18%, dan specificity turun ke 59,75 sampai 69,09%. PR-AUC sendiri hampir tetap di sekitar 21%, jadi yang berubah adalah trade-off, bukan kemampuan ranking model. Dayan akan melanjutkan ke feature importance dan benchmark pemrosesan.",
)

heading(doc, "PEMBICARA 3 - DAYAN FHURI (240705121)", 1)
para(doc, "Slide 8-10  |  Target: 3,5 menit", size=10.3, bold=True, color=TEAL, space_after=5, align=WD_ALIGN_PARAGRAPH.LEFT)

slide_para(
    doc,
    "Slide 8 - Feature importance GBT.",
    "Terima kasih, Salsabila. Di bagian ini saya akan melihat fitur yang paling berpengaruh pada GBT dan hasil benchmark pemrosesan. Untuk feature importance, indeks hasil one-hot encoding sudah kami petakan kembali ke nama fitur asli. Kontribusi terbesar datang dari number_inpatient sebesar 10,16%, lalu num_lab_procedures 7,10%, num_medications 6,48%, time_in_hospital 5,62%, age_numeric 4,73%, dan number_diagnoses 4,09%. Perlu diingat, nilai ini menunjukkan kontribusi prediktif, bukan hubungan sebab-akibat.",
)
slide_para(
    doc,
    "Slide 9 - CSV dan Parquet.",
    "Untuk benchmark pertama, kami membandingkan pembacaan file CSV dan Parquet pada data train 79.455 baris dengan tiga kali pengulangan. CSV berukuran 12,24 MB dan rata-rata membutuhkan 1,250 detik, sedangkan Parquet hanya 1,35 MB dan 0,300 detik. Artinya, Parquet sekitar 9,1 kali lebih kecil dan 4,2 kali lebih cepat.",
)
slide_para(
    doc,
    "Slide 10 - pandas dan PySpark.",
    "Benchmark kedua memakai Logistic Regression yang sama pada subset 10%, 25%, 50%, dan 100% data. Pada 10% data, pandas butuh sekitar 1,00 detik sedangkan PySpark 8,21 detik. Pada 100% data, pandas 5,77 detik dan PySpark 15,53 detik, sehingga pandas sekitar 2,7 kali lebih cepat. Penyebabnya antara lain overhead JVM, scheduling, dan parallelism yang terbatas di 2 vCPU. Meski begitu, Spark tetap relevan untuk data yang jauh lebih besar atau beberapa node. Nazwa akan melanjutkan ke pembahasan dan penutup.",
)

heading(doc, "PEMBICARA 4 - NAZWA SALSABILA (240705139)", 1)
para(doc, "Slide 11-14  |  Target: 3,5 menit", size=10.3, bold=True, color=TEAL, space_after=5, align=WD_ALIGN_PARAGRAPH.LEFT)

slide_para(
    doc,
    "Slide 11 - Pembahasan.",
    "Terima kasih, Dayan. Dari hasil tadi, kami melihat tidak ada satu model yang dominan. GBT sedikit lebih tinggi di PR-AUC, sedangkan LR lebih tinggi di accuracy dan ROC-AUC. Class weighting berhasil menaikkan recall, tetapi harus dibayar dengan false positive yang lebih banyak. Untuk pemrosesan, Parquet lebih efisien dan pandas lebih cepat pada ukuran data ini, sementara Spark baru menunjukkan keunggulannya pada skala yang lebih besar. Jadi, pilihan model klinis sebenarnya bergantung pada mana yang lebih mahal bagi rumah sakit: false negative atau false positive.",
)
slide_para(
    doc,
    "Slide 12 - Limitasi dan rekomendasi.",
    "Kami juga menyadari penelitian ini punya keterbatasan. Test set hanya dievaluasi sekali, threshold masih 0,5, tuning hanya mencakup empat kombinasi, datasetnya berasal dari satu sistem dan periode lama, serta lingkungan pengujiannya hanya 2 vCPU. Untuk pengembangan berikutnya, kami menyarankan threshold tuning dan kalibrasi probabilitas, validasi silang atau bootstrap, rekayasa fitur, pengujian Spark pada data yang lebih besar atau klaster, serta validasi eksternal.",
)
slide_para(
    doc,
    "Slide 13 - Kesimpulan.",
    "Kesimpulannya, empat model sudah selesai kami evaluasi. GBT memperoleh PR-AUC tertinggi 21,78%, sedangkan LR unggul di accuracy 67,39% dan ROC-AUC 66,37%. Class weighting menaikkan recall dari 1,86% menjadi 54,11 sampai 59,73%, tetapi false positive ikut meningkat. Parquet 9,1 kali lebih kecil dan 4,2 kali lebih cepat, sementara pandas 2,7 kali lebih cepat dari Spark pada skala data ini. Tidak ada model yang dominan; pemilihannya bergantung pada tujuan dan skala data.",
)
slide_para(
    doc,
    "Slide 14 - Penutup.",
    "Terakhir, kami menggunakan dataset UCI Diabetes 130-US Hospitals dan referensi utama yang tercantum di slide. Kode dan hasil lengkap dapat dilihat di repositori GitHub kami, github.com/alsyaarscptr/BD2026_U1_Kel02_UAS. Terima kasih atas perhatiannya, kami siap menerima pertanyaan.",
)

heading(doc, "PANDUAN SINGKAT Q&A (10 MENIT)", 1)
para(
    doc,
    "Kalau ada pertanyaan, anggota menjawab sesuai bagiannya: Alsya untuk data, pipeline, dan tuning; Salsabila untuk metrik, hasil, dan error analysis; Dayan untuk feature importance dan benchmark; Nazwa untuk pembahasan, limitasi, dan rekomendasi. Anggota lain boleh melengkapi, tetapi sebaiknya tidak memotong pembicara yang sedang menjawab.",
    space_after=6,
)
para(
    doc,
    "Untuk pertanyaan yang sering muncul, jawabannya bisa dirangkum seperti ini. GBT dipilih karena PR-AUC-nya paling tinggi, meskipun selisih dengan LR tipis. Recall baseline rendah karena data tidak seimbang dan baseline tidak memakai class weighting; setelah class weighting, false positive memang naik. pandas lebih cepat karena overhead Spark relatif besar untuk 79 ribu baris di 2 vCPU. Feature importance hanya menunjukkan kontribusi prediktif, bukan sebab-akibat, dan SMOTE belum kami pakai karena fokus penelitian ini adalah perbandingan empat model dengan class weighting.",
)

doc.save(OUT)
doc.save(OUT_RINGKAS)
print(OUT)
print(OUT_RINGKAS)
