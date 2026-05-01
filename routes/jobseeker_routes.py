from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from models.job_model import Job
from models.user_model import User
from models.application_model import Application
from models.resume_model import Resume
from routes.email_service import send_application_confirmation_email, send_new_application_email_to_employer

jobseeker = Blueprint("jobseeker", __name__)

@jobseeker.route("/jobs")
def search_jobs():
    """Redirect old search to new advanced search"""
    return redirect(url_for('search.search_jobs'))

@jobseeker.route("/job/<int:job_id>")
def view_job(job_id):
    """View a specific job"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    job = Job.get_by_id(job_id)
    if not job:
        flash("Job not found")
        return redirect(url_for('search.search_jobs'))
    
    # Check if job is saved
    from models.search_model import SavedJob
    user_id = session['user_id']
    is_saved = SavedJob.is_saved(user_id, job_id)
    
    job['is_saved'] = is_saved
    
    return render_template("jobseeker/job_detail.html", job=job)

@jobseeker.route("/job/<int:job_id>/apply", methods=['GET', 'POST'])
def apply_job(job_id):
    """Apply for a job"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    job = Job.get_by_id(job_id)
    if not job:
        flash("Job not found")
        return redirect(url_for('search.search_jobs'))
    
    user_id = session['user_id']
    
    # Check if already applied
    existing_application = Application.get_by_user_and_job(user_id, job_id)
    if existing_application:
        flash("You have already applied for this job")
        return redirect(url_for('jobseeker.view_job', job_id=job_id))
    
    if request.method == 'POST':
        # Create application
        cover_letter = request.form.get('cover_letter', '')
        resume_id = request.form.get('resume_id')
        
        if not resume_id:
            flash("Please select a resume")
            return redirect(url_for('jobseeker.apply_job', job_id=job_id))
        
        # Use static method to create application
        Application.create(
            job_id=job_id,
            seeker_id=user_id,
            resume=resume_id,
            status='applied'
        )
        
        # Send email to applicant
        applicant = User.get_by_id(user_id)
        send_application_confirmation_email(
            applicant['name'],
            applicant['email'],
            job['title'],
            "Job Portal"  # Company name could be retrieved from employer details
        )
        
        # Send email to employer
        employer = User.get_by_id(job['employer_id'])
        send_new_application_email_to_employer(
            employer['name'],
            employer['email'],
            applicant['name'],
            job['title'],
            applicant['email']
        )
        
        flash("Application submitted successfully!", "success")
        return redirect(url_for('jobseeker.view_job', job_id=job_id))
    
    # Get user's resumes for the apply form
    user_resumes = Resume.get_by_user(user_id)
    
    return render_template("jobseeker/apply.html", job=job, user_resumes=user_resumes)



@jobseeker.route("/profile", methods=["GET", "POST"])
def manage_profile():
    if 'user_id' not in session or session.get('user_role') != 'jobseeker':
        return redirect(url_for('auth.login'))
    
    user = User.get_by_id(session['user_id'])
    
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        
        User.update_profile(session['user_id'], name, email)
        flash("Profile updated successfully!")
        return redirect(url_for('jobseeker.manage_profile'))
    
    return render_template("jobseeker/profile.html", user=user)

@jobseeker.route("/my_applications")
def my_applications():
    if 'user_id' not in session or session.get('user_role') != 'jobseeker':
        return redirect(url_for('auth.login'))
    
    applications = Application.get_by_seeker(session['user_id'])
    return render_template("jobseeker/applications.html", applications=applications)

