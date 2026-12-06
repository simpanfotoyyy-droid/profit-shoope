import io
import re
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Profit Shopee Pro", layout="wide")
st.title("Kalkulator Profit per Produk & Variasi Shopee")


def parse_rupiah(series):
    def clean_val(v):
        s = str(v).strip()
        if not s or s.lower() in ("nan", "none", "-"):
            return 0.0
        s = re.sub(r"[^\d.,-]", "", s)
        if not s:
            return 0.0
        if "." in s and "," in s:
            if s.rfind(",") > s.rfind("."):
                s = s.replace(".", "").replace(",", ".")
            else:
                s = s.replace(",", "")
        elif "." in s:
            parts = s.split(".")
            if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3):
                s = s.replace(".", "")
        elif "," in s:
            parts = s.split(",")
            if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3):
                s = s.replace(",", "")
            else:
                s = s.replace(",", ".")
        try:
            return float(s)
        except ValueError:
            return 0.0

    return series.apply(clean_val)


def cari_kolom(columns, kandidat):
    cols_lower = {str(c).strip().lower(): c for c in columns}
    for k in kandidat:
        if k.lower() in cols_lower:
            return cols_lower[k.lower()]
    for k in kandidat:
        for cl, orig in cols_lower.items():
            if k.lower() in cl:
                return orig
    return None


with st.sidebar:
    st.header("Pengaturan Biaya Shopee")
    biaya_proses = st.number_input(
        "Biaya Proses per Pesanan Selesai (Rp)", min_value=0, value=1250, step=50
    )
    persen_admin = st.number_input(
        "Biaya Admin Shopee (%)", min_value=0.0, max_value=100.0, value=10.0, step=0.5
    )
    persen_gox = st.number_input(
        "Biaya GOX / Gratis Ongkir Xtra (%)",
        min_value=0.0,
        max_value=100.0,
        value=9.0,
        step=0.5,
    )

    st.divider()
    st.header("Tampilan Produk")
    pisah_variasi = st.checkbox(
        "Pisahkan per Variasi (STD, Jumbo, dll)",
        value=True,
        help="Centang agar tiap variasi produk tampil di baris terpisah dan bisa diisi HPP berbeda.",
    )

    st.divider()
    st.subheader("Master HPP & Iklan")
    st.caption(
        "Kosongkan jika baru pertama kali. Isi HPP & Iklan di tabel sebelah kanan dulu, lalu klik 'Simpan Master HPP' untuk dipakai lain kali."
    )
    file_hpp = st.file_uploader(
        "Upload Master HPP (.csv atau .xlsx)", type=["csv", "xlsx"]
    )

uploaded_file = st.file_uploader(
    "Upload Laporan Pesanan Shopee (Order.completed....xlsx) dari menu: Pesanan Saya -> Selesai -> Export",
    type=["xlsx", "csv"],
)

if uploaded_file:
    if uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file, dtype=str)
    else:
        excel_file = pd.ExcelFile(uploaded_file)
        sheet = st.selectbox("Pilih Sheet Excel:", excel_file.sheet_names)
        header_row = st.number_input(
            "Baris judul kolom (biarkan 0 untuk file Order.completed):",
            min_value=0,
            value=0,
        )
        df = pd.read_excel(uploaded_file, sheet_name=sheet, header=header_row, dtype=str)

    df.columns = [str(c).strip() for c in df.columns]
    cols = list(df.columns)

    def_order = cari_kolom(cols, ["No. Pesanan", "Order ID", "ID Pesanan"])
    def_status = cari_kolom(cols, ["Status Pesanan", "Order Status"])
    def_produk = cari_kolom(cols, ["Nama Produk", "Product Name"])
    def_variasi = cari_kolom(cols, ["Nama Variasi", "Variation Name", "Variasi"])
    def_qty = cari_kolom(cols, ["Jumlah", "Quantity", "Qty"])
    def_omzet = cari_kolom(
        cols,
        [
            "Total Harga Produk",
            "Total Pembayaran",
            "Harga Setelah Diskon",
            "Subtotal",
        ],
    )

    if not def_produk or not def_qty or not def_omzet:
        st.error(
            "File yang di-upload bukan Laporan Pesanan Shopee (kolom 'Nama Produk', 'Jumlah', atau 'Total Harga Produk' tidak ditemukan). "
            "Pastikan kamu download dari menu: Pesanan Saya -> tab Selesai -> Export."
        )
        st.write("Kolom yang terbaca di file ini:", cols)
        st.stop()

    with st.expander("Sesuaikan Nama Kolom (Opsional)"):
        c1, c2 = st.columns(2)
        kolom_order = c1.selectbox(
            "Kolom No. Pesanan:", cols, index=cols.index(def_order) if def_order else 0
        )
        kolom_produk = c2.selectbox(
            "Kolom Nama Produk:", cols, index=cols.index(def_produk)
        )
        kolom_variasi = (
            c1.selectbox(
                "Kolom Nama Variasi:", cols, index=cols.index(def_variasi)
            )
            if def_variasi
            else None
        )
        kolom_qty = c2.selectbox(
            "Kolom Jumlah Terjual (Qty):", cols, index=cols.index(def_qty)
        )
        kolom_omzet = c1.selectbox(
            "Kolom Total Harga Produk / Omzet:", cols, index=cols.index(def_omzet)
        )
        filter_selesai = st.checkbox(
            "Hitung hanya pesanan berstatus 'Selesai'", value=True
        )
        kolom_status = (
            st.selectbox("Kolom Status Pesanan:", cols, index=cols.index(def_status))
            if def_status
            else None
        )

    data = df.copy()
    if filter_selesai and kolom_status:
        status_str = data[kolom_status].astype(str).str.lower()
        if status_str.str.contains("selesai|completed").any():
            data = data[status_str.str.contains("selesai|completed")].copy()

    if data.empty:
        st.warning("Tidak ada pesanan berstatus 'Selesai' di file ini.")
        st.stop()

    data["_qty"] = parse_rupiah(data[kolom_qty])
    data["_omzet"] = parse_rupiah(data[kolom_omzet])
    data["_order"] = data[kolom_order].astype(str).str.strip()
    data["_produk"] = data[kolom_produk].fillna("Tanpa Nama").astype(str).str.strip()

    # Pengaman jika Excel Shopee memotong 3 angka nol di belakang
    total_qty_cek = data["_qty"].sum()
    rata2_harga = (data["_omzet"].sum() / total_qty_cek) if total_qty_cek > 0 else 0
    auto_kali_1000 = 0 < rata2_harga < 500

    with st.sidebar:
        st.divider()
        kali_seribu = st.checkbox(
            "Koreksi harga kurang 000 (x1.000)",
            value=auto_kali_1000,
            help="Otomatis aktif jika Excel Shopee membaca Rp 10.000 menjadi 10.",
        )

    if kali_seribu:
        data["_omzet"] = data["_omzet"] * 1000.0

    # Biaya proses Rp 1.250 per pesanan unik (dibagi rata jika 1 pesanan beli >1 item)
    jumlah_baris_per_order = data.groupby("_order")["_order"].transform("count")
    data["_biaya_proses"] = biaya_proses / jumlah_baris_per_order

    pakai_variasi = pisah_variasi and (kolom_variasi is not None)

    if pakai_variasi:
        data["_variasi"] = (
            data[kolom_variasi]
            .fillna("-")
            .astype(str)
            .str.strip()
            .replace({"": "-", "nan": "-", "None": "-"})
        )
        group_cols = ["_produk", "_variasi"]
    else:
        group_cols = ["_produk"]

    ringkas = (
        data.groupby(group_cols, as_index=False)
        .agg(
            Terjual=("_qty", "sum"),
            Pesanan=("_order", "nunique"),
            Omzet_Rp=("_omzet", "sum"),
            Biaya_Proses_Rp=("_biaya_proses", "sum"),
        )
        .sort_values(["_produk", "Omzet_Rp"], ascending=[True, False])
        .reset_index(drop=True)
        .rename(
            columns={
                "_produk": "Nama Produk",
                "_variasi": "Variasi",
                "Omzet_Rp": "Omzet (Rp)",
                "Biaya_Proses_Rp": "Biaya Proses (Rp)",
            }
        )
    )

    ringkas["HPP / Pcs (Rp)"] = 0.0
    ringkas["Iklan (%)"] = 0.0

    # Muat Master HPP & Iklan jika di-upload
    if file_hpp is not None:
        try:
            if file_hpp.name.endswith(".csv"):
                df_hpp = pd.read_csv(file_hpp)
            else:
                df_hpp = pd.read_excel(file_hpp)

            col_p = cari_kolom(df_hpp.columns, ["Nama Produk", "Produk"])
            col_v = cari_kolom(df_hpp.columns, ["Variasi", "Nama Variasi"])
            col_h = cari_kolom(df_hpp.columns, ["HPP / Pcs (Rp)", "HPP per Pcs (Rp)", "HPP"])
            col_i = cari_kolom(df_hpp.columns, ["Iklan (%)", "Biaya Iklan (%)", "Iklan"])

            if col_p and col_h:
                df_hpp["_p"] = df_hpp[col_p].fillna("").astype(str).str.strip()
                df_hpp["_h"] = pd.to_numeric(df_hpp[col_h], errors="coerce").fillna(0.0)
                df_hpp["_i"] = (
                    pd.to_numeric(df_hpp[col_i], errors="coerce").fillna(0.0)
                    if col_i
                    else 0.0
                )

                if pakai_variasi and col_v:
                    df_hpp["_v"] = (
                        df_hpp[col_v]
                        .fillna("-")
                        .astype(str)
                        .str.strip()
                        .replace({"": "-", "nan": "-"})
                    )
                    map_hpp = dict(zip(zip(df_hpp["_p"], df_hpp["_v"]), df_hpp["_h"]))
                    map_iklan = dict(zip(zip(df_hpp["_p"], df_hpp["_v"]), df_hpp["_i"]))
                    kunci = list(zip(ringkas["Nama Produk"], ringkas["Variasi"]))
                    ringkas["HPP / Pcs (Rp)"] = [map_hpp.get(k, 0.0) for k in kunci]
                    ringkas["Iklan (%)"] = [map_iklan.get(k, 0.0) for k in kunci]
                else:
                    map_hpp = dict(zip(df_hpp["_p"], df_hpp["_h"]))
                    map_iklan = dict(zip(df_hpp["_p"], df_hpp["_i"]))
                    ringkas["HPP / Pcs (Rp)"] = ringkas["Nama Produk"].map(map_hpp).fillna(0.0)
                    ringkas["Iklan (%)"] = ringkas["Nama Produk"].map(map_iklan).fillna(0.0)
                st.success("Master HPP & Iklan berhasil dimuat otomatis!")
        except Exception:
            st.error("File Master HPP tidak valid. Pastikan memakai file hasil tombol 'Simpan Master HPP'.")

    st.divider()
    st.subheader("1. Isi HPP & Biaya Iklan (%) per Produk / Variasi")
    st.info(
        "Klik langsung angka pada kolom **HPP / Pcs (Rp)** dan **Iklan (%)** di tiap baris variasi (misal STD vs Jumbo), lalu tekan Enter."
    )

    kolom_edit = (
        ["Nama Produk", "Variasi", "Terjual", "Omzet (Rp)", "HPP / Pcs (Rp)", "Iklan (%)"]
        if pakai_variasi
        else ["Nama Produk", "Terjual", "Omzet (Rp)", "HPP / Pcs (Rp)", "Iklan (%)"]
    )
    kolom_terkunci = (
        ["Nama Produk", "Variasi", "Terjual", "Omzet (Rp)"]
        if pakai_variasi
        else ["Nama Produk", "Terjual", "Omzet (Rp)"]
    )

    editor_key = (
        f"editor_{uploaded_file.name}_{file_hpp.name if file_hpp else 'none'}"
        f"_{pakai_variasi}_{kali_seribu}"
    )
    edited = st.data_editor(
        ringkas[kolom_edit],
        key=editor_key,
        disabled=kolom_terkunci,
        column_config={
            "Terjual": st.column_config.NumberColumn(format="%d"),
            "Omzet (Rp)": st.column_config.NumberColumn(format="Rp %d"),
            "HPP / Pcs (Rp)": st.column_config.NumberColumn(
                min_value=0, step=500, format="Rp %d"
            ),
            "Iklan (%)": st.column_config.NumberColumn(
                min_value=0.0, max_value=100.0, step=0.5, format="%.1f%%"
            ),
        },
        use_container_width=True,
        hide_index=True,
    )

    kolom_master = (
        ["Nama Produk", "Variasi", "HPP / Pcs (Rp)", "Iklan (%)"]
        if pakai_variasi
        else ["Nama Produk", "HPP / Pcs (Rp)", "Iklan (%)"]
    )
    master_csv = edited[kolom_master].to_csv(index=False).encode("utf-8")
    st.download_button(
        "Simpan Master HPP & Iklan (.csv) untuk dipakai bulan depan",
        data=master_csv,
        file_name="master_hpp_shopee.csv",
        mime="text/csv",
    )

    # Hitung potongan dan profit bersih
    hasil = edited.copy()
    hasil["Biaya Proses (Rp)"] = ringkas["Biaya Proses (Rp)"].values
    hasil["Total HPP (Rp)"] = hasil["Terjual"] * hasil["HPP / Pcs (Rp)"]
    hasil["Biaya Iklan (Rp)"] = hasil["Omzet (Rp)"] * (hasil["Iklan (%)"] / 100.0)
    hasil["Biaya Admin (Rp)"] = hasil["Omzet (Rp)"] * (persen_admin / 100.0)
    hasil["Biaya GOX (Rp)"] = hasil["Omzet (Rp)"] * (persen_gox / 100.0)
    hasil["Total Potongan Shopee (Rp)"] = (
        hasil["Biaya Admin (Rp)"] + hasil["Biaya GOX (Rp)"] + hasil["Biaya Proses (Rp)"]
    )
    hasil["Profit Bersih (Rp)"] = (
        hasil["Omzet (Rp)"]
        - hasil["Total HPP (Rp)"]
        - hasil["Biaya Iklan (Rp)"]
        - hasil["Total Potongan Shopee (Rp)"]
    )
    hasil["Margin (%)"] = hasil.apply(
        lambda r: (r["Profit Bersih (Rp)"] / r["Omzet (Rp)"] * 100)
        if r["Omzet (Rp)"] > 0
        else 0.0,
        axis=1,
    )

    total_pesanan = data["_order"].nunique()
    total_omzet = hasil["Omzet (Rp)"].sum()
    total_hpp = hasil["Total HPP (Rp)"].sum()
    total_iklan = hasil["Biaya Iklan (Rp)"].sum()
    total_pot_shopee = hasil["Total Potongan Shopee (Rp)"].sum()
    total_profit = hasil["Profit Bersih (Rp)"].sum()
    total_margin = (total_profit / total_omzet * 100) if total_omzet > 0 else 0.0

    st.divider()
    st.subheader(f"2. Ringkasan Total ({total_pesanan:,} Pesanan Selesai)")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Omzet", f"Rp {total_omzet:,.0f}")
    m2.metric("Potongan Shopee (Admin+GOX+1.250)", f"Rp {total_pot_shopee:,.0f}")
    m3.metric("Total HPP + Iklan", f"Rp {(total_hpp + total_iklan):,.0f}")
    m4.metric("Profit Bersih", f"Rp {total_profit:,.0f}", f"{total_margin:.1f}%")

    st.subheader("3. Rincian Keuntungan per Produk & Variasi")
    kolom_tampil = (["Nama Produk", "Variasi"] if pakai_variasi else ["Nama Produk"]) + [
        "Terjual",
        "Omzet (Rp)",
        "Total HPP (Rp)",
        "Iklan (%)",
        "Biaya Iklan (Rp)",
        "Biaya Admin (Rp)",
        "Biaya GOX (Rp)",
        "Biaya Proses (Rp)",
        "Profit Bersih (Rp)",
        "Margin (%)",
    ]
    st.dataframe(
        hasil[kolom_tampil].style.format(
            {
                "Terjual": "{:,.0f}",
                "Omzet (Rp)": "Rp {:,.0f}",
                "Total HPP (Rp)": "Rp {:,.0f}",
                "Iklan (%)": "{:.1f}%",
                "Biaya Iklan (Rp)": "Rp {:,.0f}",
                "Biaya Admin (Rp)": "Rp {:,.0f}",
                "Biaya GOX (Rp)": "Rp {:,.0f}",
                "Biaya Proses (Rp)": "Rp {:,.0f}",
                "Profit Bersih (Rp)": "Rp {:,.0f}",
                "Margin (%)": "{:.1f}%",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        hasil.to_excel(writer, index=False, sheet_name="Profit_Per_Variasi")
    st.download_button(
        "Download Laporan Profit Lengkap (.xlsx)",
        data=buffer.getvalue(),
        file_name="laporan_profit_shopee.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
