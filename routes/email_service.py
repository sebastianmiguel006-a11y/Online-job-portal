from flask_mail import Mail, Message
from flask import current_app, render_template_string
import threading

mail = Mail()

def init_mail(app):
    """Initialize Flask-Mail with the Flask app"""
    mail.init_app(app)

def send_async_email(app, msg):
    """Send email asynchronously in a background thread"""
    with app.app_context():
        try:
            mail.send(msg)
        except Exception as e:
            print(f"Error sending email: {e}")

def send_email(subject, recipients, text_body=None, html_body=None):
    """
    Send an email
    
    Args:
        subject: Email subject
        recipients: List of recipient email addresses
        text_body: Plain text email body
        html_body: HTML email body
    """
    print(f"[EMAIL DEBUG] Attempting to send email to {recipients} with subject: {subject}")
    if not isinstance(recipients, list):
        recipients = [recipients]
    
    msg = Message(subject, recipients=recipients)
    if text_body:
        msg.body = text_body
    if html_body:
        msg.html = html_body
    
    # Send asynchronously to avoid blocking
    thread = threading.Thread(
        target=send_async_email,
        args=(current_app._get_current_object(), msg)
    )
    thread.daemon = True
    thread.start()

def send_application_confirmation_email(applicant_name, applicant_email, job_title, company_name):
    """Send confirmation email to job seeker after applying"""
    subject = f"Application Received - {job_title}"
    
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c3e50;">Application Confirmation</h2>
                
                <p>Dear {applicant_name},</p>
                
                <p>Thank you for applying for the position of <strong>{job_title}</strong> at <strong>{company_name}</strong>.</p>
                
                <p>We have received your application and will review it carefully. You will be notified about the status of your application within 5-7 business days.</p>
                
                <p>In the meantime, if you have any questions, please don't hesitate to contact us.</p>
                
                <p>Best regards,<br>The {company_name} Team</p>
                
                <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                <p style="font-size: 12px; color: #666;">
                    This is an automated email. Please do not reply to this message.
                </p>
            </div>
        </body>
    </html>
    """
    
    send_email(subject, [applicant_email], html_body=html_body)

def send_new_application_email_to_employer(employer_name, employer_email, applicant_name, job_title, applicant_email):
    """Send notification email to employer when new application received"""
    subject = f"New Application - {job_title}"
    
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c3e50;">New Application Received</h2>
                
                <p>Dear {employer_name},</p>
                
                <p>A new candidate has applied for your job post: <strong>{job_title}</strong></p>
                
                <p><strong>Candidate Details:</strong></p>
                <ul>
                    <li><strong>Name:</strong> {applicant_name}</li>
                    <li><strong>Email:</strong> {applicant_email}</li>
                </ul>
                
                <p>Please log in to your dashboard to review the application and corresponding resume.</p>
                
                <p>Best regards,<br>Job Portal Team</p>
                
                <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                <p style="font-size: 12px; color: #666;">
                    This is an automated email. Please do not reply to this message.
                </p>
            </div>
        </body>
    </html>
    """
    
    send_email(subject, [employer_email], html_body=html_body)

def send_application_status_email(applicant_name, applicant_email, job_title, status, message=""):
    """Send application status update email to job seeker"""
    status_display = status.upper()
    subject_prefix = "Accepted" if status.lower() == "accepted" else "Updated"
    subject = f"Application {subject_prefix} - {job_title}"
    
    status_color = "#27ae60" if status.lower() == "accepted" else "#e74c3c"
    
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c3e50;">Application Status Update</h2>
                
                <p>Dear {applicant_name},</p>
                
                <p>We have an update regarding your application for <strong>{job_title}</strong>.</p>
                
                <p style="padding: 10px; background-color: #f0f0f0; border-left: 4px solid {status_color}; font-weight: bold;">
                    Status: <span style="color: {status_color};">{status_display}</span>
                </p>
                
                {f"<p>{message}</p>" if message else ""}
                
                <p>Thank you for your interest in our organization.</p>
                
                <p>Best regards,<br>Job Portal Team</p>
                
                <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                <p style="font-size: 12px; color: #666;">
                    This is an automated email. Please do not reply to this message.
                </p>
            </div>
        </body>
    </html>
    """
    
    send_email(subject, [applicant_email], html_body=html_body)

def send_message_notification_email(recipient_name, recipient_email, sender_name, message_preview):
    """Send notification email when user receives a message"""
    subject = f"New Message from {sender_name}"
    
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c3e50;">New Message</h2>
                
                <p>Dear {recipient_name},</p>
                
                <p>You have received a new message from <strong>{sender_name}</strong>.</p>
                
                <p style="padding: 10px; background-color: #f0f0f0; border-left: 4px solid #3498db;">
                    <strong>Preview:</strong><br>
                    {message_preview[:200]}{'...' if len(message_preview) > 200 else ''}
                </p>
                
                <p>Please log in to your account to view the full message and reply.</p>
                
                <p>Best regards,<br>Job Portal Team</p>
                
                <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                <p style="font-size: 12px; color: #666;">
                    This is an automated email. Please do not reply to this message.
                </p>
            </div>
        </body>
    </html>
    """
    
    send_email(subject, [recipient_email], html_body=html_body)

def send_job_posted_email(employer_name, job_title, job_location, job_salary):
    """Send confirmation email to employer when job is posted"""
    subject = f"Job Posted Successfully - {job_title}"
    
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c3e50;">Job Posted Successfully</h2>
                
                <p>Dear {employer_name},</p>
                
                <p>Your job posting has been successfully published on Job Portal.</p>
                
                <p><strong>Job Details:</strong></p>
                <ul>
                    <li><strong>Title:</strong> {job_title}</li>
                    <li><strong>Location:</strong> {job_location}</li>
                    <li><strong>Salary:</strong> {job_salary if job_salary else 'Negotiable'}</li>
                </ul>
                
                <p>Your job will now be visible to job seekers. You can view applications in your employer dashboard.</p>
                
                <p>Best regards,<br>Job Portal Team</p>
                
                <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                <p style="font-size: 12px; color: #666;">
                    This is an automated email. Please do not reply to this message.
                </p>
            </div>
        </body>
    </html>
    """
    
    send_email(subject, [employer_name], html_body=html_body)


def send_user_auth_code_email(user_name, user_email, code, action="login"):
    """Send a user authentication code to the user email."""
    subject = "Your Job Portal verification code"
    action_label = "Login" if action == "login" else "Signup"

    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c3e50;">{action_label} Code</h2>
                <p>Dear {user_name},</p>
                <p>Your {action_label.lower()} code is:</p>
                <p style="font-size: 24px; font-weight: bold; color: #2c3e50;">{code}</p>
                <p>This code is valid for 3 minutes.</p>
                <p>Please keep it safe and use it as soon as possible.</p>
                <p>Thank you for using Job Portal.</p>
                <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                <p style="font-size: 12px; color: #666;">This is an automated email. Please do not reply to this message.</p>
            </div>
        </body>
    </html>
    """

    send_email(subject, [user_email], html_body=html_body)


def send_welcome_email(user_name, user_email, role, auth_code=None):
    """Send welcome email to new user"""
    subject = "Welcome to Job Portal!"
    
    role_specific = f"As a {role}, you can {get_role_description(role)}" if role else ""
    
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c3e50;">Welcome to Job Portal!</h2>
                
                <p>Dear {user_name},</p>
                
                <p>Thank you for joining Job Portal. We're excited to have you on board!</p>
                
                {f"<p>{role_specific}</p>" if role_specific else ""}
                
                {f"<p>Your signup code is: <strong>{auth_code}</strong></p>" if auth_code else ""}
                
                <p>You can now:</p>
                <ul>
                    <li>Create and manage your profile</li>
                    <li>Search and apply for jobs</li>
                    <li>Connect with employers and other professionals</li>
                </ul>
                
                <p>If you have any questions or need assistance, please don't hesitate to contact us.</p>
                
                <p>Best regards,<br>Job Portal Team</p>
                
                <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                <p style="font-size: 12px; color: #666;">
                    This is an automated email. Please do not reply to this message.
                </p>
            </div>
        </body>
    </html>
    """
    
    send_email(subject, [user_email], html_body=html_body)

def get_role_description(role):
    """Get role-specific description"""
    descriptions = {
        "jobseeker": "search for jobs, build your resume, and apply to positions that match your skills",
        "employer": "post jobs, manage applications, and find the perfect candidates",
        "admin": "manage users and oversee the platform"
    }
    return descriptions.get(role.lower(), "use the platform")
