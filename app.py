from flask import Flask, render_template, redirect, url_for
from config import Config
from routes.email_service import init_mail

app = Flask(__name__)
app.config.from_object(Config)
init_mail(app)
app.secret_key = app.config["SECRET_KEY"]

@app.route("/")
def home():
    return render_template("home.html")

from routes.auth_routes import auth
from routes.admin_routes import admin
from routes.jobseeker_routes import jobseeker
from routes.employer_routes import employer
from routes.resume_routes import resume_bp
from routes.search_routes import search_bp
from routes.messaging_routes import messaging

app.register_blueprint(auth)
app.register_blueprint(admin)
app.register_blueprint(jobseeker)
app.register_blueprint(employer)
app.register_blueprint(resume_bp)
app.register_blueprint(search_bp)
app.register_blueprint(messaging)

if __name__ == "__main__":
    app.run(debug=True)

