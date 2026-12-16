from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")
OUT_DIR = ROOT / "reports"
OUT = OUT_DIR / "BD2026_U1_Kel02_UAS_Naskah_Presentasi_Ringkas.docx"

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


def para(doc, text, size=11, bold=False, italic=False, color=None, space_after=4, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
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
    p.paragraph_format.space_before = Pt(10 if level == 1 else 7)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    if level == 1:
        set_font(r, 14, bold=True, color=NAVY)
    elif level == 2:
        set_font(r, 11.5, bold=True, color=TEAL)
    else:
        set_font(r, 10.5, bold=True, color=NAVY)
    return p


def bullet(doc, text, size=10.5):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.08
    r = p.add_run(text)
    set_font(r, size)
    return p


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def table(doc, headers, rows, widths, font_size=9.3, align_left_cols=()):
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
sec.top_margin = Cm(2.2)
sec.bottom_margin = Cm(2.2)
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
r = p.add_run("NASKAH & PEMBAGIAN PRESENTASI UAS BIG DATA")
set_font(r, 16, bold=True, color=NAVY)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(2)
r = p.add_run("Perbandingan Empat Model dan Dua Skenario Pemrosesan\nuntuk Prediksi Readmisi Diabetes 30 Hari")
set_font(r, 12.5, bold=True, color=NAVY)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(8)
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

heading(doc, "Cara pakai naskah ini", 1)
bullet(doc, "Naskah ini panduan, bukan untuk dibaca kata per kata. Ucapkan dengan bahasa sendiri dan lihat slide sesekali.")
bullet(doc, "Setiap pembicara punya target waktu. Kalau melewati 30-40 detik dari target, percepat bagian contoh; jangan lewati angka utama.")
bullet(doc, "Kalimat transisi di bagian akhir pembicara sebaiknya diucapkan sambil menoleh ke pembicara berikutnya.")
bullet(doc, "Saat Q&A, anggota yang menjawab pertanyaan sesuai topiknya. Anggota lain boleh membantu melengkapi, tapi jangan saling memotong.")
bullet(doc, "Angka yang dipakai adalah hasil final, bukan smoke test. Jangan menyebut angka smoke test di presentasi.")

# Pembicara 1
heading(doc, "PEMBICARA 1 - ALSYA ARISCA PUTRI (240705067)", 1)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(3)
r = p.add_run("Slide 1-4  |  Target: 4 menit  |  Fokus: pembukaan, konteks, data, metodologi.")
set_font(r, 10.5, bold=True, color=TEAL)

heading(doc, "Slide 1 - Pembukaan", 3)
bullet(doc, "Perkenalan singkat: nama, kelompok, dan tujuan UAS.")
bullet(doc, "Tujuan: membandingkan 4 model dan 2 skenario pemrosesan untuk readmisi diabetes 30 hari.")
bullet(doc, "Tekankan: bukan hanya accuracy, tetapi kemampuan mendeteksi readmisi.")

heading(doc, "Slide 2 - Latar belakang & tujuan", 3)
bullet(doc, "Readmisi 30 hari penting untuk mutu layanan dan biaya; pasien diabetes berisiko tinggi.")
bullet(doc, "Kelas readmisi hanya sekitar 11,2% dari encounter.")
bullet(doc, "Baseline UTS: accuracy 88,62%, tetapi recall positif 1,86% (42 dari 2.262 readmisi).")
bullet(doc, "Pertanyaan UAS: apakah model lebih kompleks dan class weighting bisa meningkatkan deteksi?")

heading(doc, "Slide 3 - Data & pipeline", 3)
bullet(doc, "Dataset UCI: 101.766 encounter, 50 kolom, 18,3 MB, periode 1999-2008.")
bullet(doc, "Pipeline Bronze-Silver-Gold-Quarantine; 2.426 baris dikarantina; 99.340 baris siap model.")
bullet(doc, "Split patient-level 80/20, seed 42: train 79.455 (9.052 positif), test 19.885 (2.262 positif).")
bullet(doc, "Fitur: 9 numerik + 31 kategorikal; 160 dimensi setelah one-hot encoding.")

heading(doc, "Slide 4 - Empat model & tuning", 3)
bullet(doc, "Model: Logistic Regression, Decision Tree, Random Forest, Gradient-Boosted Trees.")
bullet(doc, "Class weight untuk menangani ketidakseimbangan kelas.")
bullet(doc, "Tuning: 4 kombinasi per model; TrainValidationSplit 80/20, seed 42, metrik PR-AUC.")
bullet(doc, "Test set hanya dipakai sekali setelah model terbaik dipilih.")
para(doc, "(Menoleh ke Salsabila) Salsabila, lanjut ke hasil evaluasi.", italic=True, color=GRAY)

# Pembicara 2
heading(doc, "PEMBICARA 2 - SALSABILA ASY SYIFA (240706035)", 1)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(3)
r = p.add_run("Slide 5-7  |  Target: 4 menit  |  Fokus: metrik, hasil model, error analysis.")
set_font(r, 10.5, bold=True, color=TEAL)

heading(doc, "Slide 5 - Evaluasi & lingkungan", 3)
bullet(doc, "Accuracy saja menyesatkan karena kelas positif minoritas.")
bullet(doc, "Metrik utama: PR-AUC dan recall positif; pendukung: F1+, precision+, specificity, ROC-AUC, confusion matrix.")
bullet(doc, "Test set: 19.885 baris (2.262 positif).")
bullet(doc, "Lingkungan: Google Colab, PySpark 4.0.0, Python 3.13.18, Java 17, 2 vCPU, RAM 12,67 GB.")

heading(doc, "Slide 6 - Hasil empat model", 3)
bullet(doc, "PR-AUC: GBT 21,78% > LR 21,56% > RF 20,49% > DT 13,18%.")
bullet(doc, "Selisih GBT-LR hanya 0,21 poin persentase; praktis setara.")
bullet(doc, "LR unggul accuracy 67,39% dan ROC-AUC 66,37%; GBT 66,13% dan 66,04%.")
bullet(doc, "DT recall tertinggi 59,73%, tetapi PR-AUC paling rendah.")
bullet(doc, "Tidak ada model yang dominan di semua metrik.")

heading(doc, "Slide 7 - Analisis kesalahan", 3)
bullet(doc, "Baseline: 42 TP, 43 FP; recall 1,86%; specificity 99,76%.")
bullet(doc, "Class weighting: TP naik ke 1.224-1.351, tetapi FP menjadi 5.447-7.093.")
bullet(doc, "Precision positif turun dari 49,41% ke 16-18%; specificity turun ke 59,75-69,09%.")
bullet(doc, "PR-AUC hampir tetap: yang berubah adalah trade-off, bukan kualitas ranking.")
para(doc, "(Menoleh ke Dayan) Dayan, lanjut ke fitur dan benchmark pemrosesan.", italic=True, color=GRAY)

# Pembicara 3
heading(doc, "PEMBICARA 3 - DAYAN FHURI (240705121)", 1)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(3)
r = p.add_run("Slide 8-10  |  Target: 3,5 menit  |  Fokus: feature importance dan benchmark pemrosesan.")
set_font(r, 10.5, bold=True, color=TEAL)

heading(doc, "Slide 8 - Feature importance GBT", 3)
bullet(doc, "Fitur teratas: number_inpatient 10,16%; num_lab_procedures 7,10%; num_medications 6,48%.")
bullet(doc, "Lalu time_in_hospital 5,62%, age_numeric 4,73%, number_diagnoses 4,09%.")
bullet(doc, "Indeks one-hot sudah dipetakan kembali ke nama fitur.")
bullet(doc, "Feature importance menunjukkan kontribusi prediksi, bukan hubungan sebab-akibat.")

heading(doc, "Slide 9 - Benchmark A: CSV vs Parquet", 3)
bullet(doc, "Data train 79.455 baris; 3 run; operasi baca + count + groupBy.")
bullet(doc, "CSV: 12,24 MB; 1,250 ± 0,391 detik.")
bullet(doc, "Parquet: 1,35 MB; 0,300 ± 0,037 detik.")
bullet(doc, "Parquet 9,1 kali lebih kecil dan 4,2 kali lebih cepat.")

heading(doc, "Slide 10 - Benchmark B: pandas vs PySpark", 3)
bullet(doc, "Logistic Regression yang sama; subset 10%, 25%, 50%, 100%; 3 run.")
bullet(doc, "10% data: pandas 1,00 detik vs PySpark 8,21 detik.")
bullet(doc, "100% data: pandas 5,77 detik vs PySpark 15,53 detik; pandas 2,7 kali lebih cepat.")
bullet(doc, "Penyebab: overhead JVM, scheduling, dan parallelism di 2 vCPU.")
bullet(doc, "Spark tetap relevan untuk data lebih besar atau klaster multi-node.")
para(doc, "(Menoleh ke Nazwa) Nazwa, silakan lanjut ke pembahasan dan penutup.", italic=True, color=GRAY)

# Pembicara 4
heading(doc, "PEMBICARA 4 - NAZWA SALSABILA (240705139)", 1)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(3)
r = p.add_run("Slide 11-14  |  Target: 3,5 menit  |  Fokus: pembahasan, limitasi, kesimpulan, penutup.")
set_font(r, 10.5, bold=True, color=TEAL)

heading(doc, "Slide 11 - Pembahasan", 3)
bullet(doc, "Model: tidak ada yang dominan; GBT unggul tipis PR-AUC, LR unggul accuracy/ROC-AUC.")
bullet(doc, "Kelas: class weighting menaikkan recall, tetapi false positive ikut naik.")
bullet(doc, "Pemrosesan: Parquet lebih efisien; pandas lebih cepat di skala ini; Spark untuk skala lebih besar.")
bullet(doc, "Pilihan model klinis bergantung pada biaya false negative versus false positive.")

heading(doc, "Slide 12 - Limitasi & rekomendasi", 3)
bullet(doc, "Limitasi: satu kali evaluasi test, threshold 0,5, tuning 4 kombinasi, dataset lama/satu sistem, 2 vCPU.")
bullet(doc, "Rekomendasi: threshold tuning dan kalibrasi; cross-validation/bootstrap; rekayasa fitur.")
bullet(doc, "Uji Spark pada data lebih besar/klaster multi-node dan lakukan validasi eksternal.")

heading(doc, "Slide 13 - Kesimpulan", 3)
bullet(doc, "Empat model selesai; GBT PR-AUC tertinggi 21,78%; LR accuracy 67,39% dan ROC-AUC 66,37%.")
bullet(doc, "Class weighting: recall 1,86% menjadi 54,11-59,73%, tetapi FP meningkat.")
bullet(doc, "Parquet 9,1 kali lebih kecil dan 4,2 kali lebih cepat; pandas 2,7 kali lebih cepat dari Spark.")
bullet(doc, "Tidak ada model dominan; pemilihan bergantung tujuan dan skala data.")

heading(doc, "Slide 14 - Penutup", 3)
bullet(doc, "Sebut referensi utama dan dataset UCI secara singkat.")
bullet(doc, "Repo: github.com/alsyaarscptr/BD2026_U1_Kel02_UAS.")
bullet(doc, "Ucapkan terima kasih dan buka Q&A.")

# Q&A
doc.add_page_break()
heading(doc, "PANDUAN CEPAT Q&A (10 MENIT)", 1)
bullet(doc, "Alsya: data, pipeline, model setup, tuning.")
bullet(doc, "Salsabila: metrik, hasil, baseline, error analysis.")
bullet(doc, "Dayan: feature importance, CSV/Parquet, pandas/Spark.")
bullet(doc, "Nazwa: pembahasan, limitasi, kesimpulan, rekomendasi.")
para(doc, "Jawaban singkat yang bisa dipakai:", bold=True, size=10.5, space_after=3)
bullet(doc, "Kenapa GBT? PR-AUC tertinggi tipis; LR tetap unggul accuracy/ROC-AUC, jadi tidak ada dominasi.")
bullet(doc, "Kenapa recall baseline rendah? Data tidak seimbang dan baseline tanpa class weighting.")
bullet(doc, "Kenapa FP naik? Class weighting menggeser model agar lebih sensitif terhadap kelas positif.")
bullet(doc, "Kenapa pandas lebih cepat? Overhead Spark besar di 79 ribu baris dan 2 vCPU.")
bullet(doc, "Apakah feature importance kausal? Tidak; hanya kontribusi prediktif.")
bullet(doc, "Kenapa tidak SMOTE? Fokus pada 4 model MLlib dan class weighting; SMOTE menjadi pengembangan berikutnya.")

heading(doc, "Cek waktu latihan", 2)
bullet(doc, "Alsya 4 menit; Salsabila 4 menit; Dayan 3,5 menit; Nazwa 3,5 menit.")
bullet(doc, "Total 15 menit; sisakan 10 menit untuk Q&A.")
bullet(doc, "Latihan minimal 2 kali dengan timer; jangan membaca bullet kata per kata.")

doc.save(OUT)
print(OUT)
