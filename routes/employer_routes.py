from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from models.job_model import Job
from models.user_model import User
from routes.email_service import send_job_posted_email

employer = Blueprint("employer", __name__)

@employer.route("/post_job", methods=["GET","POST"])
def post_job():
    if 'user_id' not in session or session.get('user_role') != 'employer':
        return redirect(url_for('auth.login'))

    if request.method == "POST":

        title = request.form["title"]
        description = request.form["description"]
        salary = request.form["salary"]
        location = request.form["location"]
        experience = request.form.get("experience", "")
        employer_id = session['user_id']

        Job.create(title, description, salary, location, experience, employer_id)
        
        # Send confirmation email to employer
        employer = User.get_by_id(employer_id)
        send_job_posted_email(
            employer['email'],
            title,
            location,
            salary
        )
        
        flash("Job posted successfully!", "success")

    return render_template("employer/post_job.html")

