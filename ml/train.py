"""
Pelatihan model klasifikasi butir kegiatan (B14).

Model : TF-IDF (unigram + bigram) + Logistic Regression (scikit-learn)
Kelas : selesai, pending, kendala, improvement
Input : --data  CSV data LATIH (berlabel)
        --uji   CSV data UJI (berlabel), terpisah dari data latih
        Kolom minimal: butir_kegiatan, label. Disarankan juga: minggu, sumber.
        Baris dengan sumber berawalan S (mis. S01) = data sintetis:
        hanya dipakai untuk melatih, tidak pernah dipakai untuk menguji.
Output: model.joblib  dan  laporan_evaluasi.txt

Cara pakai (dari folder proyek, venv aktif):
    python ml/train.py --data ml/data/latih.csv --uji ml/data/uji.csv
"""
import argparse
import re
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline

LABELS = ["selesai", "pending", "kendala", "improvement"]
TARGET_F1 = 0.80


def bersihkan(teks: str) -> str:
    """Normalisasi untuk pembanding aturan: huruf kecil, hapus simbol, rapikan spasi."""
    teks = str(teks).lower()
    teks = re.sub(r"[^a-z0-9\s]", " ", teks)
    return re.sub(r"\s+", " ", teks).strip()


def buat_pipeline() -> Pipeline:
    return Pipeline([
        # Pembersihan memakai fitur bawaan scikit-learn (huruf kecil + token alfanumerik),
        # tanpa fungsi buatan sendiri, agar model.joblib bisa dimuat dari aplikasi Django mana pun.
        ("tfidf", TfidfVectorizer(lowercase=True, token_pattern=r"(?u)\b[a-z0-9]{2,}\b",
                                  ngram_range=(1, 2), sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", C=3)),
    ])


# ---------------------------------------------------------------- baseline aturan
# Pembanding sederhana (kata kunci). Urutan prioritas: kendala > pending > selesai > improvement
ATURAN = [
    ("kendala", ["kendala", "masalah", "hambatan", "gagal", "error", "terlambat", "belum bisa",
                 "belum lengkap", "tidak bisa", "rusak", "kurang"]),
    ("pending", ["menunggu", "tertunda", "ditunda", "dilanjutkan", "belum selesai", "belum dikerjakan",
                 "akan dilanjutkan", "proses", "pending"]),
    ("selesai", ["selesai", "sudah", "telah", "berhasil", "tuntas", "dikirim", "terkirim"]),
    ("improvement", ["usul", "saran", "perbaikan", "meningkatkan", "optimalkan", "mempelajari",
                     "inisiatif", "perbaiki", "efisien"]),
]


def prediksi_aturan(teks: str) -> str:
    t = bersihkan(teks)
    for label, kata in ATURAN:
        if any(k in t for k in kata):
            return label
    return "selesai"


# ---------------------------------------------------------------- utilitas
def baca_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig")
    df.columns = [c.strip().lower() for c in df.columns]
    perlu = {"butir_kegiatan", "label"}
    if not perlu.issubset(df.columns):
        raise SystemExit(f"Kolom wajib tidak lengkap di {path}. Ditemukan: {list(df.columns)}")
    for kolom in ("minggu", "sumber"):
        if kolom not in df.columns:
            df[kolom] = "NA"
    df = df.dropna(subset=["butir_kegiatan", "label"]).copy()
    df["butir_kegiatan"] = df["butir_kegiatan"].astype(str).str.strip()
    df["label"] = df["label"].astype(str).str.strip().str.lower()
    df = df[df["butir_kegiatan"] != ""]
    tidak_valid = sorted(set(df["label"]) - set(LABELS))
    if tidak_valid:
        raise SystemExit(f"Label tidak dikenal di {path}: {tidak_valid}. Harus salah satu dari {LABELS}")
    return df.reset_index(drop=True)


def laporan_kelas(y_true, y_pred) -> str:
    return classification_report(y_true, y_pred, labels=LABELS, zero_division=0, digits=3)


def matriks(y_true, y_pred) -> str:
    cm = confusion_matrix(y_true, y_pred, labels=LABELS)
    kepala = "baris=aktual, kolom=prediksi\n" + " " * 14 + "".join(f"{l[:9]:>11}" for l in LABELS)
    baris = [f"{LABELS[i]:<14}" + "".join(f"{v:>11}" for v in cm[i]) for i in range(len(LABELS))]
    return "\n".join([kepala] + baris)


def sintetis_mask(df: pd.DataFrame) -> pd.Series:
    """Baris sintetis = kode sumber diawali huruf S (mis. S01). Hanya dipakai untuk melatih."""
    return df["sumber"].astype(str).str.upper().str.startswith("S")


def kelompok_set(df: pd.DataFrame) -> set:
    """Daftar laporan (sumber_minggu) yang ada di sebuah dataset, tanpa nilai 'NA'."""
    k = (df["sumber"].astype(str) + "_" + df["minggu"].astype(str)).unique()
    return {x for x in k if x != "NA_NA"}


def latih(x, y):
    return buat_pipeline().fit(x, y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="path CSV data latih (berlabel)")
    ap.add_argument("--uji", required=True, help="path CSV data uji (berlabel), terpisah dari latih")
    ap.add_argument("--out", default="ml/model.joblib", help="file model yang disimpan")
    ap.add_argument("--laporan", default="ml/laporan_evaluasi.txt", help="file laporan evaluasi")
    a = ap.parse_args()

    latih_df = baca_data(Path(a.data))
    uji_df = baca_data(Path(a.uji))

    # data sintetis hanya untuk melatih; kalau ada di file uji, dibuang
    sint_latih = sintetis_mask(latih_df)
    sint_uji = sintetis_mask(uji_df)
    buang_uji = int(sint_uji.sum())
    uji = uji_df[~sint_uji].reset_index(drop=True)
    if len(uji) == 0:
        raise SystemExit("Data uji kosong setelah data sintetis dibuang.")
    lat_asli = latih_df[~sint_latih].reset_index(drop=True)
    lat_buat = latih_df[sint_latih].reset_index(drop=True)

    # cegah kebocoran: satu laporan (sumber_minggu) tidak boleh ada di latih DAN uji
    bersama = sorted(kelompok_set(lat_asli) & kelompok_set(uji))
    if bersama:
        raise SystemExit("Laporan berikut ada di latih DAN uji (kebocoran data): " + ", ".join(bersama))

    # kalimat persis sama di latih dan uji: hanya peringatan
    sama = pd.merge(lat_asli[["butir_kegiatan"]].drop_duplicates(),
                    uji[["butir_kegiatan"]].drop_duplicates(), on="butir_kegiatan")

    h_lat = pd.concat([lat_asli, lat_buat])["label"].value_counts().reindex(LABELS, fill_value=0)
    h_uji = uji["label"].value_counts().reindex(LABELS, fill_value=0)

    keluaran = [
        f"Data latih: {len(latih_df)} baris (asli={len(lat_asli)}, sintetis={len(lat_buat)})",
        f"Data uji   : {len(uji)} baris asli" + (f" (dibuang {buang_uji} baris sintetis)" if buang_uji else ""),
        "Jumlah per label, latih: " + ", ".join(f"{l}={h_lat[l]}" for l in LABELS),
        "Jumlah per label, uji  : " + ", ".join(f"{l}={h_uji[l]}" for l in LABELS),
    ]
    kurang = [l for l in LABELS if h_lat[l] < 5]
    if kurang:
        raise SystemExit("Label dengan data latih < 5 baris: " + ", ".join(kurang) + ". Tambah data dulu.")
    kosong_uji = [l for l in LABELS if h_uji[l] == 0]
    if kosong_uji:
        keluaran.append("PERINGATAN: data uji tidak punya baris untuk: " + ", ".join(kosong_uji)
                        + ". F1 kelas ini otomatis 0 dan menurunkan F1 macro.")
    lemah = [l for l in LABELS if 0 < h_uji[l] < 5]
    if lemah:
        keluaran.append("PERINGATAN: data uji < 5 baris untuk: " + ", ".join(lemah)
                        + ". Hasil kelas ini belum stabil.")
    if len(sama):
        keluaran.append(f"PERINGATAN: {len(sama)} kalimat persis sama muncul di latih dan uji.")

    # ---- evaluasi: latih pada data latih, uji pada data uji (asli saja)
    x_tr = pd.concat([lat_asli["butir_kegiatan"], lat_buat["butir_kegiatan"]])
    y_tr = pd.concat([lat_asli["label"], lat_buat["label"]])
    model_eval = latih(x_tr, y_tr)

    x_te = uji["butir_kegiatan"]
    y_true = uji["label"].values
    y_pred = model_eval.predict(x_te)
    y_base = np.array([prediksi_aturan(t) for t in x_te])

    dukungan = pd.Series(y_true).value_counts().reindex(LABELS, fill_value=0)
    f1_model = f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0)
    f1_base = f1_score(y_true, y_base, labels=LABELS, average="macro", zero_division=0)
    keluaran += [
        "",
        "Metode evaluasi: latih pada data latih (asli + sintetis), uji pada data uji (asli saja, file terpisah).",
        "Jumlah data uji per label: " + ", ".join(f"{l}={dukungan[l]}" for l in LABELS), "",
        "== MODEL (TF-IDF + Logistic Regression) ==", laporan_kelas(y_true, y_pred),
        "Confusion matrix:", matriks(y_true, y_pred), "",
        "== PEMBANDING (aturan kata kunci) ==", laporan_kelas(y_true, y_base), "",
        f"F1 macro model     : {f1_model:.3f}",
        f"F1 macro pembanding: {f1_base:.3f}",
        f"Selisih            : {f1_model - f1_base:+.3f}",
        f"Target F1 >= {TARGET_F1:.2f}: " + ("TERCAPAI" if f1_model >= TARGET_F1 else "belum tercapai"),
    ]

    # ---- model final: dilatih ulang dengan latih + uji (asli + sintetis), lalu disimpan
    x_all = list(x_tr) + list(uji["butir_kegiatan"])
    y_all = list(y_tr) + list(uji["label"])
    final = latih(x_all, y_all)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": final, "labels": LABELS, "jumlah_data": len(x_all),
                 "f1_macro_evaluasi": float(f1_model)}, a.out)
    keluaran += ["", f"Model final (latih + uji) disimpan ke: {a.out}"]

    teks = "\n".join(keluaran)
    print(teks)
    Path(a.laporan).parent.mkdir(parents=True, exist_ok=True)
    Path(a.laporan).write_text(teks, encoding="utf-8")


if __name__ == "__main__":
    main()