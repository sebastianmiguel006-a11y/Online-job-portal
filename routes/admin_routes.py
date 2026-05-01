from flask import Blueprint, render_template
from models.user_model import User
from models.job_model import Job

admin = Blueprint("admin", __name__)

@admin.route("/admin/dashboard")
def dashboard():

    users = User.get_all()
    jobs = Job.get_all()
    job_seekers = [u for u in users if u['role'] == 'jobseeker']
    employers = [u for u in users if u['role'] == 'employer']

    return render_template("admin/dashboard.html", users=users, jobs=jobs, job_seekers=job_seekers, employers=employers)


@admin.route("/admin/job-seekers")
def manage_job_seekers():

    users = User.get_all()
    job_seekers = [u for u in users if u['role'] == 'jobseeker']

    return render_template("admin/manage_jobseekers.html", job_seekers=job_seekers)


@admin.route("/admin/employers")
def manage_employers():

    users = User.get_all()
    employers = [u for u in users if u['role'] == 'employer']

    return render_template("admin/manage_employers.html", employers=employers)


@admin.route("/admin/jobs")
def manage_jobs():

    jobs = Job.get_all()

    return render_template("admin/manage_jobs.html", jobs=jobs)



