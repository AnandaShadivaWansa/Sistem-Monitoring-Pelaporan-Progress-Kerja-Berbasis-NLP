## Pemisahan Data Latih dan Uji

| Berkas | Baris | Keterangan |
|---|---|---|
| latih.csv | 948 | 849 baris sumber kantor (K), 99 baris sumber magang (L) |
| uji.csv | 270 | Seluruhnya sumber kantor (K) |

Jumlah per label:

| Label | Latih | Uji |
|---|---|---|
| selesai | 376 | 90 |
| pending | 415 | 117 |
| kendala | 81 | 33 |
| improvement | 76 | 30 |

### Pemeriksaan kebocoran data

- Skrip pelatihan (`ml/train.py`) berhenti jika ada laporan yang sama di data latih dan uji. Pada pelatihan terakhir tidak ada laporan yang tumpang tindih.
- Tidak ada kalimat yang persis sama antara data latih dan data uji.
- Model evaluasi dilatih hanya dengan data latih. Data uji hanya dipakai untuk menghitung metrik. Model final dilatih ulang dengan latih dan uji setelah evaluasi selesai.

### Catatan

- 220 dari 270 baris uji memiliki teks yang identik dengan baris di `kantor.csv`. Baris tersebut tidak ada di data latih, tetapi sumber datanya sama.
- Data latih memuat catatan magang yang muncul lebih dari satu kali, sehingga jumlah informasi unik di latih lebih kecil dari 948 baris.
- Kelas improvement dan kendala pada data uji berjumlah kecil (30 dan 33 baris), sehingga F1 kedua kelas tersebut memiliki ketidakpastian yang lebih besar.

### Hasil evaluasi pada data uji

- Macro F1 model: 0,953 (target RPP minimal 0,80)
- Macro F1 pembanding aturan kata kunci: 0,602
- 5-fold grouped cross-validation pada 1218 baris: rata-rata 0,937 (sd 0,015)