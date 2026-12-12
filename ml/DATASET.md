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

- Sembilan baris uji memiliki kemiripan kata di atas 80% dengan baris latih, dan labelnya sama dengan baris latih tersebut. Sebagian besar berupa kalimat template, misalnya pemasangan CCTV.
- Tidak ada teks yang duplikat di dalam data latih.
- Kelas improvement dan kendala pada data uji berjumlah kecil (30 dan 33 baris), sehingga F1 kedua kelas tersebut memiliki ketidakpastian yang lebih besar.

### Hasil evaluasi pada data uji

- Macro F1 model: 0,953 (target RPP minimal 0,80)
- Macro F1 pembanding aturan kata kunci: 0,602
- 5-fold grouped cross-validation pada 1218 baris: rata-rata 0,937 (sd 0,015)