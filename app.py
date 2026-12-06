import streamlit as st
import pandas as pd

st.set_page_config(page_title="Hitung Profit Shopee", layout="centered")
st.title("Kalkulator Keuntungan Laporan Shopee")

uploaded_file = st.file_uploader(
    "Upload laporan Shopee (.xlsx atau .csv)", type=["xlsx", "csv"]
)

if uploaded_file:
    # Baca file CSV atau Excel
    if uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        excel_file = pd.ExcelFile(uploaded_file)
        sheet = st.selectbox("Pilih Sheet Excel:", excel_file.sheet_names)
        header_row = st.number_input(
            "Baris judul kolom (mulai dari 0):", min_value=0, value=0
        )
        df = pd.read_excel(uploaded_file, sheet_name=sheet, header=header_row)

    st.subheader("Pratinjau Data")
    st.dataframe(df.head(5))

    # Pilih kolom penghasilan / dana dilepas / komisi
    kolom_uang = st.selectbox(
        "Pilih kolom Dana Masuk / Total Penghasilan / Komisi:", df.columns
    )

    # Bersihkan format angka (hapus Rp, titik/koma teks jika terbaca string)
    nilai_bersih = (
        df[kolom_uang]
        .astype(str)
        .str.replace(r"[^\d.-]", "", regex=True)
    )
    df["_dana_masuk"] = pd.to_numeric(nilai_bersih, errors="coerce").fillna(0)

    total_masuk = df["_dana_masuk"].sum()

    st.divider()
    st.subheader("Input Pengeluaran")
    total_modal = st.number_input(
        "Total Modal Barang / HPP (Rp) — isi 0 jika Affiliate:",
        min_value=0,
        step=10000,
        value=0,
    )
    biaya_iklan = st.number_input(
        "Biaya Iklan / Ads & Operasional (Rp):",
        min_value=0,
        step=10000,
        value=0,
    )

    # Hitung keuntungan bersih
    total_keluar = total_modal + biaya_iklan
    profit_bersih = total_masuk - total_keluar
    margin = (profit_bersih / total_masuk * 100) if total_masuk > 0 else 0

    st.divider()
    st.subheader("Ringkasan Keuntungan")
    col1, col2, col3 = st.columns(3)
    col1.metric("Dana Masuk Shopee", f"Rp {total_masuk:,.0f}")
    col2.metric("Total Biaya & Modal", f"Rp {total_keluar:,.0f}")
    col3.metric("Profit Bersih", f"Rp {profit_bersih:,.0f}", f"{margin:.1f}%")
