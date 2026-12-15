import re

from docx import Document

HARI = ['senin', 'selasa', 'rabu', 'kamis', 'jumat']

hari_re = re.compile(r'^(senin|selasa|rabu|kamis|jumat)\b', re.IGNORECASE)
label_re = re.compile(r'^(kegiatan|masalah|tindakan|hasil)\s*:\s*(.*)$', re.IGNORECASE)


def baca_logbook(file_obj):
    """Membaca berkas logbook DOCX dan mengembalikan isi per hari.

    Hasilnya berupa dict dengan kunci nama hari (senin sampai jumat), dan
    tiap hari berisi kegiatan, masalah, tindakan, dan hasil. Bagian yang
    tidak ditemukan dibiarkan kosong.
    """
    doc = Document(file_obj)
    hasil = {
        hari: {'kegiatan': '', 'masalah': '', 'tindakan': '', 'hasil': ''}
        for hari in HARI
    }
    hari_aktif = None
    field_aktif = None

    for para in doc.paragraphs:
        teks = para.text.strip()
        if not teks:
            continue

        cocok_hari = hari_re.match(teks)
        if cocok_hari:
            hari_aktif = cocok_hari.group(1).lower()
            field_aktif = None
            continue

        # Baris sebelum judul hari (nama, minggu, judul) diabaikan.
        if hari_aktif is None:
            continue

        cocok_label = label_re.match(teks)
        if cocok_label:
            field_aktif = cocok_label.group(1).lower()
            nilai = cocok_label.group(2).strip()
            hasil[hari_aktif][field_aktif] = '' if nilai == '-' else nilai
        elif field_aktif:
            # Baris lanjutan dari field sebelumnya.
            lama = hasil[hari_aktif][field_aktif]
            hasil[hari_aktif][field_aktif] = (lama + ' ' + teks).strip()

    return hasil