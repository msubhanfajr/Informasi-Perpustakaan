from flask import Flask, render_template, request, redirect, url_for, session
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.secret_key = "perpustakaan_secret"

# ================= SIMULASI DATABASE USER =================
users = [
    {"username": "admin", "password": "12345"}
]

# ================= DATA (SIMULASI DATABASE) =================
buku_list = []
peminjaman_list = []
log_inventaris = []   # LOG INVENTARIS
auto_id_buku = 1
auto_id_pinjam = 1


# ================= DECORATOR LOGIN =================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("login"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


# ================= LANDING =================
@app.route("/")
def landing():
    if session.get("login"):
        return redirect(url_for("dashboard"))
    return render_template("landing.html")


# ================= LOGIN =================
@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("login"):
        return redirect(url_for("dashboard"))

    error = ""
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        for u in users:
            if u["username"] == username and u["password"] == password:
                session["login"] = True
                session["user"] = username
                return redirect(url_for("dashboard"))

        error = "Username atau password salah"

    return render_template("login.html", error=error)


# ================= REGISTER =================
@app.route("/register", methods=["GET", "POST"])
def register():
    error = ""
    success = ""

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirm = request.form.get("confirm")

        if not username or not password:
            error = "Form tidak boleh kosong"
        elif password != confirm:
            error = "Password tidak sama"
        elif any(u["username"] == username for u in users):
            error = "Username sudah terdaftar"
        else:
            users.append({"username": username, "password": password})
            success = "Akun berhasil dibuat, silakan login"

    return render_template("register.html", error=error, success=success)


# ================= DASHBOARD =================
@app.route("/dashboard")
@login_required
def dashboard():
    total_buku = len(buku_list)
    buku_dipinjam = sum(p["jumlah"] for p in peminjaman_list)
    buku_tersedia = sum(b["stok"] for b in buku_list)

    buku_habis = len([b for b in buku_list if b["stok"] == 0])
    buku_menipis = len([b for b in buku_list if 0 < b["stok"] <= 2])
    total_peminjam = len(set(p["nama"] for p in peminjaman_list))

    return render_template(
        "dashboard.html",
        user=session.get("user"),
        total_buku=total_buku,
        buku_dipinjam=buku_dipinjam,
        buku_tersedia=buku_tersedia,
        buku_habis=buku_habis,
        buku_menipis=buku_menipis,
        total_peminjam=total_peminjam
    )


# ================= MANAJEMEN BUKU =================
@app.route("/buku")
@login_required
def buku():
    return render_template("buku.html", buku=buku_list, log=log_inventaris)


# ================= TAMBAH BUKU (INI YANG HILANG SEBELUMNYA) =================
@app.route("/buku/tambah", methods=["POST"])
@login_required
def tambah_buku():
    global auto_id_buku

    judul = request.form.get("judul")
    penulis = request.form.get("penulis")
    stok = int(request.form.get("stok"))

    buku_list.append({
        "id": auto_id_buku,
        "judul": judul,
        "penulis": penulis,
        "stok": stok
    })

    log_inventaris.append({
        "aksi": "Tambah Buku",
        "judul": judul,
        "jumlah": stok,
        "waktu": datetime.now().strftime("%d-%m-%Y %H:%M")
    })

    auto_id_buku += 1
    return redirect(url_for("buku"))


# ================= EDIT BUKU =================
@app.route("/buku/edit/<int:id>", methods=["POST"])
@login_required
def edit_buku(id):
    for b in buku_list:
        if b["id"] == id:
            stok_lama = b["stok"]

            b["judul"] = request.form.get("judul")
            b["penulis"] = request.form.get("penulis")
            b["stok"] = int(request.form.get("stok"))

            selisih = b["stok"] - stok_lama
            if selisih != 0:
                log_inventaris.append({
                    "aksi": "Update Stok",
                    "judul": b["judul"],
                    "jumlah": selisih,
                    "waktu": datetime.now().strftime("%d-%m-%Y %H:%M")
                })
            break

    return redirect(url_for("buku"))


# ================= DELETE BUKU =================
@app.route("/buku/delete/<int:id>")
@login_required
def delete_buku(id):
    global buku_list

    for b in buku_list:
        if b["id"] == id:
            log_inventaris.append({
                "aksi": "Hapus Buku",
                "judul": b["judul"],
                "jumlah": b["stok"],
                "waktu": datetime.now().strftime("%d-%m-%Y %H:%M")
            })
            break

    buku_list = [b for b in buku_list if b["id"] != id]
    return redirect(url_for("buku"))


# ================= STOK MASUK =================
@app.route("/buku/stok", methods=["POST"])
@login_required
def stok_masuk():
    buku_id = int(request.form.get("buku_id"))
    jumlah = int(request.form.get("jumlah"))

    for b in buku_list:
        if b["id"] == buku_id:
            b["stok"] += jumlah
            log_inventaris.append({
                "aksi": "Stok Masuk",
                "judul": b["judul"],
                "jumlah": jumlah,
                "waktu": datetime.now().strftime("%d-%m-%Y %H:%M")
            })
            break

    return redirect(url_for("buku"))


# ================= EDIT PEMINJAMAN =================
@app.route("/pinjam/edit/<int:id>", methods=["POST"])
@login_required
def edit_pinjam(id):
    for p in peminjaman_list:
        if p["id"] == id:
            for b in buku_list:
                if b["id"] == p["buku_id"]:
                    # kembalikan stok lama
                    b["stok"] += p["jumlah"]

                    jumlah_baru = int(request.form.get("jumlah"))
                    nama_baru = request.form.get("nama")

                    if jumlah_baru > 0 and b["stok"] >= jumlah_baru:
                        b["stok"] -= jumlah_baru
                        p["nama"] = nama_baru
                        p["jumlah"] = jumlah_baru
                    else:
                        # batal edit → kembalikan kondisi awal
                        b["stok"] -= p["jumlah"]
                    break
            break

    return redirect(url_for("pinjam"))


# ================= DELETE PEMINJAMAN =================
@app.route("/pinjam/delete/<int:id>")
@login_required
def delete_pinjam(id):
    global peminjaman_list

    for p in peminjaman_list:
        if p["id"] == id:
            for b in buku_list:
                if b["id"] == p["buku_id"]:
                    # kembalikan stok
                    b["stok"] += p["jumlah"]
                    break
            break

    peminjaman_list = [p for p in peminjaman_list if p["id"] != id]
    return redirect(url_for("pinjam"))



# ================= PEMINJAMAN =================
@app.route("/pinjam", methods=["GET", "POST"])
@login_required
def pinjam():
    global auto_id_pinjam
    error = ""

    if request.method == "POST":
        nama = request.form.get("nama")
        buku_id = int(request.form.get("buku_id"))
        jumlah = int(request.form.get("jumlah"))

        if jumlah <= 0:
            error = "Jumlah harus lebih dari 0"
        else:
            for b in buku_list:
                if b["id"] == buku_id:
                    if b["stok"] >= jumlah:
                        b["stok"] -= jumlah
                        peminjaman_list.append({
                            "id": auto_id_pinjam,
                            "nama": nama,
                            "buku_id": buku_id,
                            "judul": b["judul"],
                            "jumlah": jumlah
                        })
                        auto_id_pinjam += 1
                    else:
                        error = "Stok buku tidak mencukupi"
                    break

    return render_template(
        "pinjam.html",
        buku=buku_list,
        pinjam=peminjaman_list,
        error=error
    )


# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)
