from flask import Flask, render_template, request, jsonify
import sqlite3
from pathlib import Path

app = Flask(__name__)
DB_PATH = Path(__file__).with_name("rekap_ip.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS semester (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nim TEXT NOT NULL,
                nama TEXT NOT NULL,
                semester INTEGER NOT NULL,
                total_sks INTEGER NOT NULL,
                total_mutu REAL NOT NULL,
                ip REAL NOT NULL,
                UNIQUE(nim, semester)
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS mata_kuliah (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                semester_id INTEGER NOT NULL,
                nama TEXT NOT NULL,
                sks INTEGER NOT NULL,
                nilai REAL NOT NULL,
                huruf TEXT NOT NULL,
                bobot REAL NOT NULL,
                FOREIGN KEY (semester_id) REFERENCES semester(id) ON DELETE CASCADE
            )
        """)

def konversi_nilai(nilai):
    # Skala contoh; sesuaikan dengan pedoman akademik resmi UNPAM.
    if nilai >= 80: return "A", 4.0
    if nilai >= 75: return "B+", 3.5
    if nilai >= 70: return "B", 3.0
    if nilai >= 65: return "C+", 2.5
    if nilai >= 60: return "C", 2.0
    if nilai >= 50: return "D", 1.0
    return "E", 0.0

@app.route("/")
def index():
    return render_template("index.html")

@app.get("/api/rekap/<nim>")
def ambil_rekap(nim):
    with get_db() as db:
        semesters = db.execute(
            "SELECT * FROM semester WHERE nim=? ORDER BY semester", (nim,)
        ).fetchall()
        hasil = []
        for sem in semesters:
            mk = db.execute(
                "SELECT nama, sks, nilai, huruf, bobot FROM mata_kuliah WHERE semester_id=? ORDER BY id",
                (sem["id"],)
            ).fetchall()
            hasil.append({
                "semester": sem["semester"], "ip": sem["ip"],
                "total_sks": sem["total_sks"],
                "mata_kuliah": [dict(x) for x in mk]
            })
        total_sks = sum(x["total_sks"] for x in semesters)
        total_mutu = sum(x["total_mutu"] for x in semesters)
    return jsonify({
        "nim": nim, "semester": hasil,
        "ipk": round(total_mutu / total_sks, 2) if total_sks else 0
    })

@app.post("/api/hitung")
def hitung():
    data = request.get_json(silent=True) or {}
    nama = str(data.get("nama", "")).strip()
    nim = str(data.get("nim", "")).strip()
    try:
        semester = int(data.get("semester"))
        mata_kuliah = data.get("mata_kuliah", [])
    except (TypeError, ValueError):
        return jsonify({"error": "Semester harus berupa angka."}), 400

    if not nama or not nim:
        return jsonify({"error": "Nama dan NIM wajib diisi."}), 400
    if semester < 1 or semester > 14:
        return jsonify({"error": "Semester harus antara 1 sampai 14."}), 400
    if not isinstance(mata_kuliah, list) or not mata_kuliah:
        return jsonify({"error": "Tambahkan minimal satu mata kuliah."}), 400

    rincian, total_sks, total_mutu = [], 0, 0.0
    for item in mata_kuliah:
        try:
            nama_mk = str(item.get("nama", "")).strip()
            sks = int(item.get("sks"))
            nilai = float(item.get("nilai"))
        except (AttributeError, TypeError, ValueError):
            return jsonify({"error": "Data mata kuliah tidak valid."}), 400
        if not nama_mk or sks < 1 or sks > 6 or not 0 <= nilai <= 100:
            return jsonify({"error": "Nama, SKS (1-6), atau nilai (0-100) tidak valid."}), 400
        huruf, bobot = konversi_nilai(nilai)
        mutu = sks * bobot
        total_sks += sks
        total_mutu += mutu
        rincian.append((nama_mk, sks, nilai, huruf, bobot))

    ip = round(total_mutu / total_sks, 2)
    try:
        with get_db() as db:
            db.execute("PRAGMA foreign_keys = ON")
            cur = db.execute("""
                INSERT INTO semester (nim,nama,semester,total_sks,total_mutu,ip)
                VALUES (?,?,?,?,?,?)
                ON CONFLICT(nim,semester) DO UPDATE SET
                    nama=excluded.nama,total_sks=excluded.total_sks,
                    total_mutu=excluded.total_mutu,ip=excluded.ip
            """, (nim,nama,semester,total_sks,total_mutu,ip))
            row = db.execute("SELECT id FROM semester WHERE nim=? AND semester=?", (nim,semester)).fetchone()
            db.execute("DELETE FROM mata_kuliah WHERE semester_id=?", (row["id"],))
            db.executemany("""
                INSERT INTO mata_kuliah (semester_id,nama,sks,nilai,huruf,bobot)
                VALUES (?,?,?,?,?,?)
            """, [(row["id"], *x) for x in rincian])
            rekap = db.execute(
                "SELECT SUM(total_sks) AS sks, SUM(total_mutu) AS mutu FROM semester WHERE nim=?",
                (nim,)
            ).fetchone()
    except sqlite3.Error:
        return jsonify({"error": "Gagal menyimpan data. Silakan coba lagi."}), 500

    ipk = round(rekap["mutu"] / rekap["sks"], 2) if rekap["sks"] else 0
    return jsonify({
        "nama": nama, "nim": nim, "semester": semester,
        "ip": ip, "ipk": ipk, "total_sks": total_sks,
        "mata_kuliah": [
            {"nama": x[0], "sks": x[1], "nilai": x[2], "huruf": x[3], "bobot": x[4]}
            for x in rincian
        ]
    })

init_db()

if __name__ == "__main__":
    app.run(debug=True)
