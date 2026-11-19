"""
Run:
    python sipsn_statistik_ke_csv.py [folder_keluaran]
"""
import csv
import html
import os
import re
import sys
import urllib.request

URL = "https://sampahnasional.kemenlh.go.id/export/statistik-pengelolaan-sampah"
RAW = "sipsn_statistik_pengelolaan_sampah_mentah.xls"
OUT = "sipsn_statistik_pengelolaan_sampah.csv"

# kolom sumber -> (nama kolom CSV, tipe)
KOLOM = [
    ("Provinsi", "provinsi", "teks"),
    ("Kota/Kabupaten", "kabupaten_kota", "teks"),
    ("Jenis TPA", "jenis_tpa", "teks"),
    ("BSU Aktif", "bsu_aktif", "bulat"),
    ("BSU Tidak Aktif", "bsu_tidak_aktif", "bulat"),
    ("Sampah Terkelola BSU", "sampah_terkelola_bsu", "desimal"),
    ("BSI Aktif", "bsi_aktif", "bulat"),
    ("BSI Tidak Aktif", "bsi_tidak_aktif", "bulat"),
    ("Sampah Terkelola BSI", "sampah_terkelola_bsi", "desimal"),
    ("Status RIPS", "status_rips", "teks"),
    ("Verifikasi Lapangan", "verifikasi_lapangan", "teks"),
    ("Timbulan (tpd)", "timbulan_tpd", "ribuan"),
    ("% S. Terkelola", "persen_terkelola", "desimal"),
    ("% S. Belum Terkelola", "persen_belum_terkelola", "desimal"),
]


def sel(teks):
    return html.unescape(re.sub(r"<[^>]+>", "", teks)).strip()


def angka(nilai, tipe):
    if nilai in ("", "-"):
        return ""
    if tipe == "teks":
        return nilai
    if tipe == "ribuan":          # "2.784" -> 2784
        return nilai.replace(".", "")
    if tipe == "desimal":         # "22,10" -> 22.10
        return nilai.replace(".", "").replace(",", ".") if "," in nilai else nilai
    return nilai.replace(".", "")  # bulat


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    data = urllib.request.urlopen(req, timeout=120).read()
    with open(os.path.join(folder, RAW), "wb") as f:
        f.write(data)

    teks = data.decode("utf-8", "replace")
    tabel = re.findall(r"<table[^>]*>(.*?)</table>", teks, re.S)
    detail = next(t for t in tabel if "Kota/Kabupaten" in t and "Jenis TPA" in t)
    baris = [[sel(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
             for r in re.findall(r"<tr[^>]*>(.*?)</tr>", detail, re.S)]
    header, isi = baris[0], baris[1:]
    idx = {h: i for i, h in enumerate(header)}

    with open(os.path.join(folder, OUT), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["no"] + [k[1] for k in KOLOM])
        n = 0
        for r in isi:
            if len(r) != len(header) or not r[idx["Kota/Kabupaten"]]:
                continue  # baris kosong atau ringkasan
            n += 1
            w.writerow([n] + [angka(r[idx[src]], tipe) for src, _, tipe in KOLOM])
    print(f"{n} baris kabupaten/kota ditulis ke {OUT}")


if __name__ == "__main__":
    main()
