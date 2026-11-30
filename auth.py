from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
from extensions import db
from models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

@auth_bp.route("/register", methods=["GET","POST"])
def register():
    if current_user.is_authenticated: return redirect(url_for("dashboard"))
    if request.method == "POST":
        name=request.form.get("name", "").strip()
        email=request.form.get("email", "").strip().lower()
        password=request.form.get("password", "")
        role=request.form["role"]
        if role not in ("audience","artist","provider"):
            flash("Choose a valid account type.", "error")
        elif not name or len(name) > 100 or not email or len(email) > 254:
            flash("Enter a valid name and email.", "error")
        elif len(password) < 12:
            flash("Password must be at least 12 characters.", "error")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
        else:
            user=User(name=name[:100],email=email[:254],role=role); user.set_password(password)
            db.session.add(user); db.session.commit(); login_user(user, remember=False)
            flash("Welcome! Your account has been created.", "success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")

@auth_bp.route("/login", methods=["GET","POST"])
def login():
    if current_user.is_authenticated: return redirect(url_for("dashboard"))
    if request.method == "POST":
        user=User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
        if user and user.check_password(request.form["password"]):
            login_user(user, remember=False); return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.", "error")
    return render_template("login.html")

@auth_bp.route("/logout", methods=["POST"])
def logout():
    logout_user(); flash("You have been logged out.", "info")
    return redirect(url_for("index"))
