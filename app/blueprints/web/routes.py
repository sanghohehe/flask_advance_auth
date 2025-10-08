from flask import render_template, request, redirect, url_for, session, flash
import requests
from . import bp

API_BASE = "http://127.0.0.1:5000"  # backend API URL

def api_headers():
    tok = session.get("access_token")
    return {"Authorization": f"Bearer {tok}"} if tok else {}

@bp.get("/")
def index():
    if session.get("access_token"):
        return redirect(url_for("web.dashboard"))
    return redirect(url_for("web.login"))

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip()
        password = request.form["password"]
        res = requests.post(f"{API_BASE}/auth/login", json={"email": email, "password": password})
        if res.status_code == 200:
            session["access_token"] = res.json()["access_token"]
            flash("Đăng nhập thành công!", "success")
            return redirect(url_for("web.dashboard"))
        flash("Sai tài khoản hoặc mật khẩu!", "danger")
    return render_template("login.html", title="Đăng nhập")

@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        confirm = request.form["confirm"]
        if password != confirm:
            flash("Mật khẩu nhập lại không khớp.", "danger")
            return render_template("register.html", title="Đăng ký")
        res = requests.post(f"{API_BASE}/auth/register", json={"email": email, "password": password})
        if res.status_code == 201:
            flash("Đăng ký thành công! Bạn có thể đăng nhập.", "success")
            return redirect(url_for("web.login"))
        # hiển thị lỗi từ API (ví dụ email đã tồn tại)
        try:
            err = res.json().get("error", "Đăng ký thất bại.")
        except Exception:
            err = "Đăng ký thất bại."
        flash(err, "danger")
    return render_template("register.html", title="Đăng ký")

@bp.get("/dashboard")
def dashboard():
    token = session.get("access_token")
    if not token:
        return redirect(url_for("web.login"))
    res = requests.get(f"{API_BASE}/users/me", headers=api_headers())
    if res.status_code != 200:
        flash("Token hết hạn, vui lòng đăng nhập lại.", "warning")
        session.pop("access_token", None)
        return redirect(url_for("web.login"))
    user = res.json()
    return render_template("dashboard.html", title="Bảng điều khiển", user=user)

@bp.get("/users")
def users():
    # chỉ admin mới xem được
    if not session.get("access_token"):
        return redirect(url_for("web.login"))
    res = requests.get(f"{API_BASE}/users", headers=api_headers())
    if res.status_code == 403:
        flash("Bạn không có quyền truy cập (cần admin).", "danger")
        return redirect(url_for("web.dashboard"))
    if res.status_code != 200:
        flash("Không tải được danh sách người dùng.", "danger")
        return redirect(url_for("web.dashboard"))
    users = res.json()
    return render_template("users.html", title="Người dùng & Vai trò", users=users)

@bp.post("/users/add-role")
def users_add_role():
    if not session.get("access_token"):
        return redirect(url_for("web.login"))
    user_id = request.form.get("user_id")
    role = (request.form.get("role") or "").strip()
    if not user_id or not role:
        flash("Thiếu user hoặc role.", "danger")
        return redirect(url_for("web.users"))
    res = requests.post(
        f"{API_BASE}/users/roles",
        headers=api_headers(),
        json={"user_id": int(user_id), "role": role}
    )
    if res.status_code == 200:
        flash("Đã gán role thành công.", "success")
    elif res.status_code == 403:
        flash("Bạn không có quyền gán role (cần admin).", "danger")
    else:
        try:
            err = res.json().get("error", "Gán role thất bại.")
        except Exception:
            err = "Gán role thất bại."
        flash(err, "danger")
    return redirect(url_for("web.users"))

@bp.get("/logout")
def logout():
    session.pop("access_token", None)
    flash("Đã đăng xuất.", "info")
    return redirect(url_for("web.login"))
