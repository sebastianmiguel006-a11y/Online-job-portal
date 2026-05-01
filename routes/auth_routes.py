import random
import string
import time

from flask import Blueprint, render_template, request, redirect, session, url_for, flash
from models.user_model import User
from routes.email_service import send_welcome_email, send_user_auth_code_email

auth = Blueprint("auth", __name__)

def _generate_user_code(length=6):
    return ''.join(random.choices(string.digits, k=length))

def _is_valid_gmail(email):
    return email.lower().endswith('@gmail.com')

@auth.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter both email and password.", "error")
            return render_template("auth/login.html", email=email)

        if not _is_valid_gmail(email):
            flash("Only Gmail addresses are allowed.", "error")
            return render_template("auth/login.html", email=email)

        user = User.get_by_email(email)

        if not user:
            flash("Invalid email or password.", "error")
            return render_template("auth/login.html", email=email)

        if user["password"] != password:
            flash("Invalid email or password.", "error")
            return render_template("auth/login.html", email=email)

        user_code = _generate_user_code()
        send_user_auth_code_email(user.get('name', email), email, user_code, action="login")
        
        session['pending_login'] = user
        session['auth_code'] = user_code
        session['auth_code_timestamp'] = time.time()
        session['auth_type'] = 'login'
        
        print(f"[AUTH CODE] Login code for {email}: {user_code}")  # Development: Show code in terminal
        
        return redirect(url_for("auth.verify_code"))

    return render_template("auth/login.html")

    return render_template("auth/login.html")


@auth.route("/verify_code", methods=["GET","POST"])
def verify_code():
    if 'auth_code' not in session or 'auth_type' not in session or 'auth_code_timestamp' not in session:
        flash("Session expired. Please try again.", "error")
        return redirect(url_for("auth.login"))

    if time.time() - session['auth_code_timestamp'] > 180:
        auth_type = session.get('auth_type')
        session.pop('pending_login', None)
        session.pop('pending_signup', None)
        session.pop('auth_code', None)
        session.pop('auth_code_timestamp', None)
        session.pop('auth_type', None)
        flash("Your verification code expired after 3 minutes. Please request a new one.", "error")
        return redirect(url_for("auth.signup" if auth_type == 'signup' else "auth.login"))
    
    if request.method == "POST":
        entered_code = request.form.get("code", "").strip()
        
        if entered_code == session['auth_code']:
            auth_type = session['auth_type']
            
            if auth_type == 'login':
                user = session['pending_login']
                session['user_id'] = user['id']
                session['user_email'] = user['email']
                session['user_role'] = user['role']
                session.pop('pending_login', None)
                session.pop('auth_code', None)
                session.pop('auth_code_timestamp', None)
                session.pop('auth_type', None)
                flash("Login successful!", "success")
                
                if user['role'] == "admin":
                    return redirect(url_for("admin.dashboard"))
                elif user['role'] == "employer":
                    return redirect(url_for("employer.post_job"))
                else:
                    return redirect(url_for("jobseeker.search_jobs"))
            
            elif auth_type == 'signup':
                signup_data = session['pending_signup']
                User.create(signup_data['name'], signup_data['email'], signup_data['password'], signup_data['role'])
                session.pop('pending_signup', None)
                session.pop('auth_code', None)
                session.pop('auth_code_timestamp', None)
                session.pop('auth_type', None)
                flash("Account verified successfully! Please log in.", "success")
                return redirect(url_for("auth.login"))
        
        else:
            flash("Invalid code. Please try again.", "error")
    
    return render_template("auth/verify_code.html")


@auth.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


@auth.route("/terms")
def terms():
    return render_template("terms.html")


@auth.route("/privacy")
def privacy():
    return render_template("privacy.html")


@auth.route("/signup", methods=["GET","POST"])
def signup():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "jobseeker")
        terms = request.form.get("terms")

        if not name or not email or not password or not confirm_password:
            flash("Please fill out all required fields.", "error")
            return render_template("auth/signup.html", name=name, email=email)

        if not _is_valid_gmail(email):
            flash("Only Gmail addresses are allowed.", "error")
            return render_template("auth/signup.html", name=name, email=email)

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("auth/signup.html", name=name, email=email)

        if not terms:
            flash("You must agree to the Terms & Privacy Policy.", "error")
            return render_template("auth/signup.html", name=name, email=email)

        if User.get_by_email(email):
            flash("An account with this email already exists.", "error")
            return render_template("auth/signup.html", name=name, email=email)

        signup_code = _generate_user_code()
        send_welcome_email(name, email, role, auth_code=signup_code)
        
        session['pending_signup'] = {'name': name, 'email': email, 'password': password, 'role': role}
        session['auth_code'] = signup_code
        session['auth_code_timestamp'] = time.time()
        session['auth_type'] = 'signup'
        
        print(f"[AUTH CODE] Signup code for {email}: {signup_code}")  # Development: Show code in terminal
        
        return redirect(url_for("auth.verify_code"))

    return render_template("auth/signup.html")

    return render_template("auth/signup.html")


