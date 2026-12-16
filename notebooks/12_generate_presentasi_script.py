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
r = p.add_run("Slide 1-4  |  Target: 4 menit  |  Tugas: membuka presentasi, menjelaskan konteks dan metodologi.")
set_font(r, 10.5, bold=True, color=TEAL)

heading(doc, "Slide 1 - Pembukaan", 3)
para(doc, "Selamat pagi, Pak/Bu dosen dan teman-teman. Kami dari Kelompok 02 Kelas U1. Saya Alsya, dan ini teman-teman saya: Salsabila, Dayan, dan Nazwa.")
para(doc, "Pada presentasi UAS ini, kami membandingkan empat model machine learning dan dua skenario pemrosesan untuk memprediksi readmisi pasien diabetes dalam 30 hari. Tujuan kami bukan cuma mencari accuracy tertinggi, tapi melihat model mana yang benar-benar berguna untuk mendeteksi readmisi.")

heading(doc, "Slide 2 - Latar belakang & tujuan UAS", 3)
para(doc, "Kenapa kami memilih topik ini? Readmisi dalam 30 hari itu penting karena jadi indikator mutu layanan rumah sakit dan juga menambah biaya. Pasien diabetes termasuk kelompok berisiko tinggi karena komplikasi, penyakit penyerta, dan pengobatan yang kompleks.")
para(doc, "Masalah utamanya ada di ketidakseimbangan kelas. Di dataset ini, readmisi kurang dari 30 hari cuma sekitar 11,2% dari seluruh encounter. Baseline UTS kami, Logistic Regression, mendapat accuracy 88,62%. Sekilas bagus, tapi recall positifnya cuma 1,86%. Artinya, dari 2.262 readmisi di test set, model cuma menangkap 42. Ini yang membuat kami penasaran: apakah model yang lebih kompleks dan pemberian bobot kelas bisa memperbaiki deteksi readmisi?")
para(doc, "Selain itu, kami juga menguji dua skenario pemrosesan: CSV versus Parquet, lalu pandas dengan scikit-learn versus PySpark dengan MLlib.")

heading(doc, "Slide 3 - Dari data mentah ke Gold", 3)
para(doc, "Datasetnya adalah Diabetes 130-US Hospitals dari UCI, berisi 101.766 encounter, 50 kolom, dan ukurannya sekitar 18,3 MB. Data ini berasal dari 130 rumah sakit di Amerika Serikat periode 1999 sampai 2008.")
para(doc, "Kami memakai pipeline berlapis: Bronze, Silver, Gold, dan Quarantine. Data mentah disimpan dulu, lalu dibersihkan dan divalidasi. Sebanyak 2.426 baris masuk karantina, misalnya karena pasien meninggal atau hospice, gender tidak valid, dan lama rawat di luar 1 sampai 14 hari. Setelah itu tersisa 99.340 baris siap model.")
para(doc, "Pembagian data dilakukan di level pasien, bukan encounter, dengan seed 42. Jadi pasien yang sama tidak muncul di train dan test sekaligus. Hasilnya, train berisi 79.455 baris dengan 9.052 positif atau 11,39%, dan test berisi 19.885 baris dengan 2.262 positif atau 11,38%. Fitur yang dipakai 9 numerik dan 31 kategorikal; setelah one-hot encoding menjadi 160 dimensi. Kami tidak memakai race dan gender sebagai fitur untuk mengurangi risiko bias.")

heading(doc, "Slide 4 - Empat model dan cara tuning", 3)
para(doc, "Ada empat model yang kami bandingkan: Logistic Regression, Decision Tree, Random Forest, dan Gradient-Boosted Trees. Semuanya memakai fitur, pembagian data, dan metrik evaluasi yang sama supaya adil.")
para(doc, "Untuk menangani ketidakseimbangan kelas, kami memberi bobot kelas menggunakan class weight, yaitu bobot invers dari frekuensi kelas di data latih. Setiap model punya empat kombinasi hyperparameter. Tuning dilakukan di dalam data latih menggunakan TrainValidationSplit 80/20 dengan seed 42 dan parallelism 2. Metrik tuning-nya PR-AUC, dan test set sama sekali tidak disentuh saat tuning.")
para(doc, "Setelah model terbaik tiap algoritma dipilih, barulah kami evaluasi sekali di test set. Nah, hasilnya akan dijelaskan oleh Salsabila.", )
para(doc, "(Menoleh ke Salsabila) Salsabila, silakan lanjut ke hasil evaluasi.", italic=True, color=GRAY)

# Pembicara 2
doc.add_page_break()
heading(doc, "PEMBICARA 2 - SALSABILA ASY SYIFA (240706035)", 1)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(3)
r = p.add_run("Slide 5-7  |  Target: 4 menit  |  Tugas: menjelaskan metrik, hasil empat model, dan analisis kesalahan.")
set_font(r, 10.5, bold=True, color=TEAL)

heading(doc, "Slide 5 - Metrik evaluasi dan lingkungan", 3)
para(doc, "Terima kasih, Alsya. Sebelum masuk hasil, saya jelaskan dulu metrik yang kami pakai. Karena kelas readmisi itu minoritas, accuracy saja bisa menyesatkan. Model yang selalu menebak kelas negatif pun bisa terlihat akurat. Karena itu, metrik utama kami adalah PR-AUC dan recall positif. Kami juga melihat F1 positif, precision positif, specificity, ROC-AUC, dan confusion matrix.")
para(doc, "Test set yang dipakai berisi 19.885 baris dengan 2.262 readmisi. Eksperimen dijalankan di Google Colab dengan Python 3.13.18, PySpark 4.0.0, Java 17, dua vCPU, RAM sekitar 12,67 GB, driver memory 4 GB, dan shuffle partition 8.")

heading(doc, "Slide 6 - Hasil empat model", 3)
para(doc, "Ini hasil final di test set. Kalau dilihat dari PR-AUC, Gradient-Boosted Trees paling tinggi, yaitu 21,78%, lalu Logistic Regression 21,56%, Random Forest 20,49%, dan Decision Tree 13,18%.")
para(doc, "Tapi selisih GBT dan Logistic Regression cuma 0,21 poin persentase, jadi secara praktis keduanya setara. Logistic Regression justru unggul di accuracy, 67,39%, dan ROC-AUC, 66,37%. GBT accuracy-nya 66,13% dan ROC-AUC-nya 66,04%. Random Forest punya F1 positif tertinggi, 27,63%, sedangkan Decision Tree punya recall positif tertinggi, 59,73%, tapi PR-AUC-nya paling rendah.")
para(doc, "Waktu tuning juga berbeda. Logistic Regression sekitar 82,4 detik dan Decision Tree 85,6 detik, sedangkan GBT 174,2 detik dan Random Forest 187,1 detik. Jadi model pohon lebih lama, tetapi belum tentu lebih unggul di metrik utama. Intinya, tidak ada satu model yang menang di semua metrik.")

heading(doc, "Slide 7 - Analisis kesalahan", 3)
para(doc, "Slide ini menurut saya yang paling penting. Di baseline UTS, Logistic Regression tanpa class weighting hanya menangkap 42 true positive, dengan 43 false positive. Recall positifnya 1,86%, specificity-nya tinggi, 99,76%. Artinya model hampir selalu menebak kelas negatif.")
para(doc, "Setelah class weighting, jumlah true positive naik jauh: Logistic Regression 1.224, Decision Tree 1.351, Random Forest 1.273, dan GBT 1.268. Tapi false positive juga naik menjadi 5.447 sampai 7.093. Precision positif turun dari 49,41% menjadi sekitar 16 sampai 18%, dan specificity turun ke 59,75-69,09%.")
para(doc, "Jadi class weighting berhasil menaikkan recall, tapi kita harus membayar dengan lebih banyak alarm palsu. Menariknya, PR-AUC tetap sekitar 21%, hampir sama dengan baseline 21,68%. Artinya, ranking risiko belum banyak membaik; yang berubah adalah trade-off keputusan. Ini akan Dayan lanjutkan ke fitur dan benchmark pemrosesan.")
para(doc, "(Menoleh ke Dayan) Dayan, silakan lanjut.", italic=True, color=GRAY)

# Pembicara 3
doc.add_page_break()
heading(doc, "PEMBICARA 3 - DAYAN FHURI (240705121)", 1)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(3)
r = p.add_run("Slide 8-10  |  Target: 3,5 menit  |  Tugas: feature importance dan dua benchmark pemrosesan.")
set_font(r, 10.5, bold=True, color=TEAL)

heading(doc, "Slide 8 - Feature importance GBT", 3)
para(doc, "Terima kasih, Salsabila. Sekarang saya lihat fitur apa yang paling berpengaruh di model GBT. Fitur teratas adalah number_inpatient, yaitu riwayat rawat inap, dengan importance 10,16%. Setelah itu num_lab_procedures 7,10%, num_medications 6,48%, time_in_hospital 5,62%, age_numeric 4,73%, number_diagnoses 4,09%, dan discharge_disposition_id kode 2 sekitar 2,57%.")
para(doc, "Ada satu hal penting: indeks fitur awalnya berupa angka karena one-hot encoding, jadi kami memetakan kembali ke nama fitur supaya interpretasinya tidak salah. Perlu diingat, feature importance ini menunjukkan kontribusi terhadap prediksi model, bukan hubungan sebab-akibat. Jadi kita tidak bisa langsung bilang 'rawat inap sebelumnya menyebabkan readmisi'; ini hanya pola prediktif.")

heading(doc, "Slide 9 - Benchmark A: CSV vs Parquet", 3)
para(doc, "Sekarang masuk ke benchmark pemrosesan. Skenario A membandingkan CSV dan Parquet pada data train yang sama, 79.455 baris. Kami mengukur waktu baca, count, dan groupBy berdasarkan label, lalu mengulangnya tiga kali.")
para(doc, "CSV berukuran 12,24 MB dengan waktu rata-rata 1,250 ± 0,391 detik. Parquet hanya 1,35 MB dengan waktu 0,300 ± 0,037 detik. Jadi Parquet sekitar 9,1 kali lebih kecil dan 4,2 kali lebih cepat, dan variasi waktunya juga lebih kecil. Untuk data antara di pipeline, Parquet jauh lebih efisien.")

heading(doc, "Slide 10 - Benchmark B: pandas vs PySpark", 3)
para(doc, "Skenario B membandingkan pandas dengan scikit-learn versus PySpark dengan MLlib, memakai algoritma yang sama, yaitu Logistic Regression, pada subset 10%, 25%, 50%, dan 100% data latih.")
para(doc, "Di 10% data, pandas butuh 1,00 detik sedangkan PySpark 8,21 detik; Spark sekitar 8,2 kali lebih lama. Di 100% data, pandas 5,77 ± 0,11 detik dan PySpark 15,53 ± 0,71 detik; Spark sekitar 2,7 kali lebih lama. Kalau dilihat dari fit saja di 100% data, pandas 3,03 detik dan PySpark 14,96 detik. Penyebabnya terutama overhead JVM, scheduling, dan parallelism di 2 vCPU. Jadi pada 79 ribu baris, pandas lebih cepat. Tapi ini bukan berarti Spark jelek; pada data yang jauh lebih besar dan klaster multi-node, hasilnya bisa berbeda.")
para(doc, "(Menoleh ke Nazwa) Selanjutnya Nazwa akan menarik kesimpulan dan pembahasan.", italic=True, color=GRAY)

# Pembicara 4
doc.add_page_break()
heading(doc, "PEMBICARA 4 - NAZWA SALSABILA (240705139)", 1)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(3)
r = p.add_run("Slide 11-14  |  Target: 3,5 menit  |  Tugas: pembahasan, limitasi, kesimpulan, penutup & moderator Q&A.")
set_font(r, 10.5, bold=True, color=TEAL)

heading(doc, "Slide 11 - Pembahasan", 3)
para(doc, "Terima kasih, Dayan. Saya akan menarik benang merah dari hasil tadi. Ada tiga poin utama.")
para(doc, "Pertama, soal model: tidak ada model yang dominan. GBT unggul tipis di PR-AUC, Logistic Regression unggul di accuracy dan ROC-AUC, Random Forest unggul di F1 positif, dan Decision Tree punya recall tertinggi tetapi kualitas ranking-nya paling rendah. Jadi pilihan model tergantung tujuan klinis dan metrik yang diprioritaskan.")
para(doc, "Kedua, soal kelas: class weighting menaikkan recall positif dari 1,86% menjadi sekitar 54-60%, tetapi false positive naik dari 43 menjadi ribuan. Dalam keputusan klinis, kita harus mempertimbangkan biaya false negative dan false positive. Jika melewatkan pasien berisiko lebih berbahaya, recall tinggi lebih penting; tetapi kalau sumber daya intervensi terbatas, precision dan specificity juga penting. Karena PR-AUC hampir tidak berubah, bobot kelas lebih banyak mengubah trade-off daripada memperbaiki ranking.")
para(doc, "Ketiga, soal pemrosesan: Parquet lebih efisien untuk data antara. pandas lebih cepat pada skala data ini, sedangkan Spark punya potensi di data yang lebih besar atau klaster multi-node.")

heading(doc, "Slide 12 - Limitasi dan rekomendasi", 3)
para(doc, "Kami juga sadar penelitian ini punya keterbatasan. Test set dievaluasi sekali, belum ada uji signifikansi atau validasi silang berulang. Threshold klasifikasi masih 0,5, jadi belum ada threshold tuning atau kalibrasi probabilitas. Ruang tuning juga hanya empat kombinasi per model. Dataset berasal dari periode 1999-2008 dan satu sistem layanan, jadi validitas eksternalnya terbatas. Eksperimen juga berjalan di 2 vCPU, bukan klaster.")
para(doc, "Rekomendasi kami: lakukan threshold tuning dan kalibrasi, ulangi evaluasi dengan cross-validation atau bootstrap, lakukan rekayasa fitur, uji Spark pada data lebih besar dan klaster multi-node, dan lakukan validasi eksternal.")

heading(doc, "Slide 13 - Kesimpulan", 3)
para(doc, "Kesimpulannya, pipeline PySpark dan split patient-level berhasil dijalankan pada 99.340 baris siap model. Empat model selesai dievaluasi. GBT memperoleh PR-AUC tertinggi, 21,78%, sedangkan Logistic Regression memperoleh accuracy 67,39% dan ROC-AUC 66,37%. Class weighting menaikkan recall positif dari 1,86% ke 54,11-59,73%, tetapi dengan kenaikan false positive. Parquet 9,1 kali lebih kecil dan 4,2 kali lebih cepat; pandas 2,7 kali lebih cepat dari PySpark pada 100% data. Tidak ada model dominan, sehingga pemilihan model dan alat harus sesuai tujuan dan skala data.")

heading(doc, "Slide 14 - Referensi dan terima kasih", 3)
para(doc, "Referensi utama kami adalah Dritsas & Trigka 2025, Emi-Johnson & Nkrumah 2025, Jharbade & Mathur 2026, Liu et al. 2024, Mishra et al. 2025, dan dataset UCI Diabetes 130-US Hospitals. Kode dan hasil sudah tersedia di GitHub: github.com/alsyaarscptr/BD2026_U1_Kel02_UAS.")
para(doc, "Terima kasih atas perhatiannya. Kami siap menjawab pertanyaan, dan tiap anggota akan menjawab sesuai bagiannya masing-masing.")

# Q&A guide
doc.add_page_break()
heading(doc, "PANDUAN CEPAT Q&A (10 MENIT)", 1)
para(doc, "Pembagian jawaban: Alsya untuk data, pipeline, model setup, tuning; Salsabila untuk metrik, hasil, baseline, error analysis; Dayan untuk feature importance dan benchmark pemrosesan; Nazwa untuk pembahasan, limitasi, kesimpulan, dan rekomendasi. Kalau pertanyaannya lintas topik, anggota yang paling dekat topik menjawab lebih dulu lalu anggota lain melengkapi.")

qa = [
    ("Kenapa memilih GBT kalau Logistic Regression lebih akurat?",
     "Karena kriteria utama kami PR-AUC dan recall positif. GBT unggul tipis di PR-AUC, 21,78% vs 21,56%, tetapi selisihnya hanya 0,21 poin persentase. Logistic Regression memang unggul di accuracy dan ROC-AUC. Jadi kami tidak mengklaim GBT dominan; keduanya praktis setara dan pilihan tergantung tujuan."),
    ("Kenapa recall baseline UTS rendah sekali?",
     "Karena data tidak seimbang dan baseline tidak memakai class weighting. Dengan threshold 0,5, model cenderung memprediksi kelas negatif. Itu terlihat dari recall 1,86%, specificity 99,76%, dan hanya 42 true positive."),
    ("Kenapa false positive naik drastis setelah class weighting?",
     "Class weighting membuat model memberi perhatian lebih pada kelas positif, jadi ambang keputusan bergeser dan lebih banyak pasien diprediksi readmisi. Itu menaikkan recall, tetapi juga false positive. Ini trade-off yang perlu diatur lewat threshold atau kalibrasi."),
    ("Kenapa pandas lebih cepat daripada Spark?",
     "Karena di data 79 ribu baris dan 2 vCPU, overhead JVM, scheduling, dan shuffle Spark lebih besar daripada manfaat paralelnya. Semakin besar data, overhead bisa teramortisasi, jadi hasil ini spesifik untuk skala tersebut."),
    ("Apakah feature importance berarti sebab-akibat?",
     "Tidak. Feature importance hanya menunjukkan seberapa besar fitur berkontribusi pada prediksi model, bukan apakah fitur itu menyebabkan readmisi."),
    ("Kenapa tidak memakai SMOTE atau model lain?",
     "Kami membatasi eksperimen pada empat algoritma MLlib dengan class weighting agar perbandingan adil dan tetap sesuai ruang waktu. SMOTE, threshold tuning, dan model lain menjadi rekomendasi pengembangan berikutnya."),
]
for i, (q, a) in enumerate(qa, 1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run(f"{i}. {q}")
    set_font(r, 10.5, bold=True, color=NAVY)
    para(doc, a, size=10.5, space_after=3)

heading(doc, "Pembagian waktu latihan", 2)
for item in [
    "Alsya: slide 1-4, target 4 menit (pembukaan singkat, jangan lebih dari 30 detik).",
    "Salsabila: slide 5-7, target 4 menit (bagian error analysis paling penting, jangan terburu-buru).",
    "Dayan: slide 8-10, target 3,5 menit (sebut angka utama, tidak perlu membaca semua angka tabel).",
    "Nazwa: slide 11-14, target 3,5 menit (kesimpulan harus selesai sebelum menit ke-15).",
    "Total 15 menit; sisakan 10 menit untuk Q&A. Latihan minimal 2 kali dengan timer.",
]:
    bullet(doc, item, size=10.3)

doc.save(OUT)
print(OUT)
