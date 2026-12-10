# Rekap IP & IPK UNPAM

Aplikasi sederhana untuk menghitung IP semester dan IPK kumulatif berdasarkan mata kuliah, SKS, dan nilai.

## Fitur
- Input identitas mahasiswa dan semester.
- Tambah/hapus mata kuliah serta atur SKS dan nilai.
- Hitung IP semester.
- Simpan data menggunakan SQLite.
- Hitung IPK kumulatif berdasarkan seluruh semester dengan NIM yang sama.
- Muat riwayat IP setiap semester.

## Menjalankan aplikasi
Disarankan menggunakan Python 3.10 atau lebih baru.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Buka http://127.0.0.1:5000 di browser.

Di Windows, aktifkan virtual environment dengan `.venv\\Scripts\\activate`.

## Catatan penting
Konversi nilai pada `konversi_nilai()` masih berupa skala contoh (A mulai 80, B+ mulai 75, dan seterusnya), bukan klaim aturan resmi Universitas Pamulang. Periksa pedoman akademik UNPAM dan sesuaikan sebelum menggunakan hasil untuk keperluan resmi. SKS mata kuliah juga harus diisi sesuai KRS.
