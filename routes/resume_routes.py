from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify, send_from_directory, send_file
import os
import json
from io import BytesIO
from werkzeug.utils import secure_filename
from models.resume_model import Resume, ResumeParsed, ResumeScore
from models.job_model import Job
from models.user_model import User
from datetime import datetime
from services.pdf_parser import (
    extract_text_from_pdf,
    parse_resume_data,
    validate_official_template_text,
    parse_official_resume_text
)
from services.gemini_service import parse_resume_with_ai, calculate_ats_score, match_resume_to_job
from services.ats_scoring import calculate_overall_ats_score
from services.report_generator import generate_ats_report, generate_official_resume_pdf
from services.resume_template_engine import ResumeData, ResumeValidator, TemplateType
import google.generativeai as genai
from flask import current_app

try:
    import pdfkit
    HAS_PDFKIT = True
except ImportError:
    pdfkit = None
    HAS_PDFKIT = False

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

# PDF processing imports
try:
    import fitz  # PyMuPDF
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False

try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

resume_bp = Blueprint('resume', __name__)

# Configuration
UPLOAD_FOLDER = 'uploads/resumes'
ALLOWED_EXTENSIONS = {'pdf'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def parse_resume_with_gemini(text):
    """Use Gemini AI to parse resume text into structured JSON"""
    try:
        # Configure Gemini AI within function context
        genai.configure(api_key=current_app.config['GEMINI_API_KEY'])
        model = genai.GenerativeModel('gemini-pro')
        prompt = f"""
        Parse the following resume text and extract key information in JSON format.
        Return only valid JSON with these fields:
        {{
            "name": "Full name",
            "contact_info": {{
                "email": "email address",
                "phone": "phone number",
                "location": "location/address"
            }},
            "skills": ["skill1", "skill2", ...],
            "work_experience": [
                {{
                    "job_title": "Job Title",
                    "company": "Company Name",
                    "duration": "Start Date - End Date",
                    "description": "Job description"
                }}
            ],
            "education": [
                {{
                    "degree": "Degree/Program",
                    "institution": "School/University",
                    "year": "Graduation Year"
                }}
            ],
            "certifications": ["cert1", "cert2", ...],
            "keywords": ["keyword1", "keyword2", ...]
        }}
        
        Resume text:
        {text}
        """
        
        response = model.generate_content(prompt)
        parsed_json = json.loads(response.text.strip())
        return parsed_json
    except Exception as e:
        print(f"Gemini parsing error: {e}")
        return None

def validate_resume_content(text):
    """Validate that extracted text actually contains resume-like content"""
    if not text or len(text.strip()) < 30:
        return False, "Content too short to be a resume"
    
    # Check for common resume sections
    resume_indicators = [
        'experience', 'education', 'skills', 'work history', 'professional experience',
        'employment', 'qualifications', 'certifications', 'projects', 'achievements', 'summary'
    ]
    
    text_lower = text.lower()
    found_indicators = sum(1 for indicator in resume_indicators if indicator in text_lower)
    
    # Check for contact information patterns
    import re
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    phone_pattern = r'(\+?1\s?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    
    has_email = bool(re.search(email_pattern, text))
    has_phone = bool(re.search(phone_pattern, text))
    
    word_count = len(text.split())
    if word_count < 40:
        if not has_email and not has_phone:
            return False, "Content too short for a resume"
        return True, "Valid resume content"
    
    if found_indicators < 1 and not has_email and not has_phone:
        return False, "No contact information or resume-like sections found"
    
    if word_count > 3000:
        return False, "Content too long for a typical resume"
    
    return True, "Valid resume content"

def parse_resume_text(text):
    """Parse resume text using Gemini AI"""
    import re

    def looks_like_name_fragment(line):
        if not line or len(line) > 40:
            return False
        lower_line = line.lower()
        bad_keywords = [
            'objective', 'summary', 'experience', 'education', 'skills', 'certifications',
            'projects', 'contact', 'address', 'phone', 'email', 'profile', 'professional',
            'work', 'employment', 'achievements', 'references', 'objective:'
        ]
        if any(keyword in lower_line for keyword in bad_keywords):
            return False
        if ':' in line or ',' in line:
            return False
        words = line.split()
        if len(words) < 1 or len(words) > 3:
            return False
        if any(re.search(r'\d', word) for word in words):
            return False
        if all(not (len(word) > 2 or (len(word) == 2 and word.endswith('.'))) for word in words):
            return False
        return True

    def looks_like_name_candidate(text):
        if not text or len(text) > 100:
            return False
        lower_text = text.lower()
        bad_keywords = [
            'objective', 'summary', 'experience', 'education', 'skills', 'certifications',
            'projects', 'contact', 'address', 'phone', 'email', 'profile', 'professional',
            'work', 'employment', 'achievements', 'references', 'objective:'
        ]
        if any(keyword in lower_text for keyword in bad_keywords):
            return False
        if ':' in text:
            return False
        words = text.split()
        if len(words) < 2 or len(words) > 7:
            return False
        if any(re.search(r'\d', word) for word in words):
            return False
        if all(not (len(word) > 2 or (len(word) == 2 and word.endswith('.'))) for word in words):
            return False
        return True

    def extract_name_from_text(text):
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        for idx, line in enumerate(lines[:10]):
            if not looks_like_name_fragment(line):
                continue
            name_candidate = line
            for next_line in lines[idx + 1:idx + 4]:
                if not looks_like_name_fragment(next_line):
                    break
                combined = f"{name_candidate} {next_line}"
                if looks_like_name_candidate(combined):
                    name_candidate = combined
                    continue
                break
            if looks_like_name_candidate(name_candidate):
                return name_candidate.strip()
        return ''

    fallback_name = extract_name_from_text(text)

    # Try Gemini first
    gemini_parsed = parse_resume_with_gemini(text)
    if gemini_parsed:
        ai_name = gemini_parsed.get('name', '').strip()
        final_name = ai_name
        if fallback_name:
            if not final_name or fallback_name.lower().startswith(final_name.lower()) or len(fallback_name.split()) > len(final_name.split()):
                final_name = fallback_name
        return {
            'name': final_name,
            'email': gemini_parsed.get('contact_info', {}).get('email', ''),
            'phone': gemini_parsed.get('contact_info', {}).get('phone', ''),
            'location': gemini_parsed.get('contact_info', {}).get('location', ''),
            'summary': text[:500],
            'skills': gemini_parsed.get('skills', []),
            'experience': gemini_parsed.get('work_experience', []),
            'education': gemini_parsed.get('education', []),
            'certifications': gemini_parsed.get('certifications', []),
            'keywords': gemini_parsed.get('keywords', [])
        }
    
    # Fallback to basic parsing
    parsed_data = {
        'name': fallback_name,
        'email': '',
        'phone': '',
        'location': '',
        'summary': '',
        'skills': [],
        'experience': [],
        'education': [],
        'certifications': [],
        'keywords': []
    }
    
    lines = text.split('\n')
    
    # Extract email
    import re
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    emails = re.findall(email_pattern, text)
    if emails:
        parsed_data['email'] = emails[0]
    
    # Extract phone
    phone_pattern = r'(\+?1\s?)?\(?(\d{3})\)?[-.\s]?(\d{3})[-.\s]?(\d{4})'
    phones = re.findall(phone_pattern, text)
    if phones:
        parsed_data['phone'] = ''.join(phones[0])
    
    # Extract skills (look for common skill keywords)
    skill_keywords = [
        'Python', 'JavaScript', 'Java', 'C++', 'SQL', 'HTML', 'CSS', 
        'React', 'Angular', 'Vue', 'Node.js', 'Django', 'Flask',
        'AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes', 'Git',
        'Machine Learning', 'Data Science', 'Analytics', 'Excel',
        'Project Management', 'Agile', 'Scrum', 'Leadership'
    ]
    
    for skill in skill_keywords:
        if skill.lower() in text.lower():
            parsed_data['skills'].append(skill)
    
    # Find a probable name from the first few lines, skipping common headings
    def looks_like_name(line):
        if not line or len(line) > 50:
            return False
        lower_line = line.lower()
        bad_keywords = [
            'objective', 'summary', 'experience', 'education', 'skills', 'certifications',
            'projects', 'contact', 'address', 'phone', 'email', 'profile', 'professional',
            'work', 'employment', 'achievements', 'references', 'objective:'
        ]
        if any(keyword in lower_line for keyword in bad_keywords):
            return False
        if ':' in line:
            return False
        words = line.split()
        if len(words) < 1 or len(words) > 4:
            return False
        if any(re.search(r'\d', word) for word in words):
            return False
        if all(len(word) <= 2 for word in words):
            return False
        return True

    def looks_like_name_fragment(line):
        if not line or len(line) > 40:
            return False
        lower_line = line.lower()
        bad_keywords = [
            'objective', 'summary', 'experience', 'education', 'skills', 'certifications',
            'projects', 'contact', 'address', 'phone', 'email', 'profile', 'professional',
            'work', 'employment', 'achievements', 'references', 'objective:'
        ]
        if any(keyword in lower_line for keyword in bad_keywords):
            return False
        if ':' in line or ',' in line:
            return False
        words = line.split()
        if len(words) < 1 or len(words) > 3:
            return False
        if any(re.search(r'\d', word) for word in words):
            return False
        if all(not (len(word) > 2 or (len(word) == 2 and word.endswith('.'))) for word in words):
            return False
        return True

    def looks_like_name_candidate(text):
        if not text or len(text) > 80:
            return False
        lower_text = text.lower()
        bad_keywords = [
            'objective', 'summary', 'experience', 'education', 'skills', 'certifications',
            'projects', 'contact', 'address', 'phone', 'email', 'profile', 'professional',
            'work', 'employment', 'achievements', 'references', 'objective:'
        ]
        if any(keyword in lower_text for keyword in bad_keywords):
            return False
        if ':' in text:
            return False
        words = text.split()
        if len(words) < 2 or len(words) > 6:
            return False
        if any(re.search(r'\d', word) for word in words):
            return False
        if all(not (len(word) > 2 or (len(word) == 2 and word.endswith('.'))) for word in words):
            return False
        return True

    parsed_data['name'] = ''
    for idx, line in enumerate(lines[:10]):
        line_text = line.strip()
        if not line_text or not looks_like_name_fragment(line_text):
            continue

        name_candidate = line_text
        # Extend across the next one or two lines if they also look like name fragments
        for next_line in lines[idx + 1:idx + 4]:
            next_text = next_line.strip()
            if not next_text:
                continue
            if not looks_like_name_fragment(next_text):
                break
            combined = f"{name_candidate} {next_text}"
            if looks_like_name_candidate(combined):
                name_candidate = combined
                continue
            break

        if looks_like_name_candidate(name_candidate):
            parsed_data['name'] = name_candidate.strip()
            break

    # Fall back to email prefix if no name is found
    if not parsed_data['name'] and parsed_data['email']:
        email_name = parsed_data['email'].split('@')[0].replace('.', ' ').replace('_', ' ')
        parsed_data['name'] = ' '.join(word.capitalize() for word in email_name.split() if len(word) > 1)

    # Get first 500 characters as summary
    parsed_data['summary'] = text[:500] if text else ''
    
    return parsed_data

def calculate_resume_score(resume_data, job):
    """Calculate ATS resume matching score using Gemini AI"""
    try:
        resume_text = json.dumps(resume_data)
        job_text = job['title'] + ' ' + job['description']
        
        prompt = f"""
        Analyze this resume against the job description and provide an ATS compatibility score from 0-100.
        Consider:
        - Keyword matching
        - Skills alignment
        - Experience relevance
        - Education requirements
        - Overall fit
        
        Return JSON format:
        {{
            "score": 85,
            "analysis": "Detailed analysis of the match...",
            "skill_matches": {{"Python": "matched", "JavaScript": "not_required"}},
            "missing_keywords": ["keyword1", "keyword2"],
            "suggestions": ["Suggestion 1", "Suggestion 2"]
        }}
        
        Resume: {resume_text}
        Job: {job_text}
        """
        
        response = model.generate_content(prompt)
        result = json.loads(response.text.strip())
        
        return result['score'], result['analysis'], result['skill_matches']
    except Exception as e:
        print(f"Gemini scoring error: {e}")
        # Fallback to basic scoring
        return calculate_basic_score(resume_data, job)

def calculate_basic_score(resume_data, job):
    """Basic scoring fallback"""
    score = 0
    skill_matches = {}
    
    # Extract job requirements
    job_text = (job['title'] + ' ' + job['description']).lower()
    resume_skills = [s.lower() for s in resume_data.get('skills', [])]
    
    # Skill matching
    skill_score = 0
    for skill in resume_skills:
        if skill in job_text:
            skill_matches[skill] = 'matched'
            skill_score += 15
        else:
            skill_matches[skill] = 'not_required'
    
    # Experience level matching
    years_match = 0
    import re
    years_pattern = r'(\d+)\s*[\+]?\s*years'
    
    resume_years = re.findall(years_pattern, resume_data.get('summary', ''), re.IGNORECASE)
    job_years = re.findall(years_pattern, job['description'], re.IGNORECASE)
    
    if resume_years and job_years:
        resume_exp = int(resume_years[0])
        job_exp = int(job_years[0])
        if resume_exp >= job_exp:
            years_match = 20
        elif resume_exp >= (job_exp * 0.7):
            years_match = 10
    
    # Location matching (basic)
    location_match = 0
    if 'location' in resume_data and job.get('location'):
        if resume_data['location'].lower() in job['location'].lower() or \
           job['location'].lower() in resume_data.get('location', '').lower():
            location_match = 15
    
    # Summary/Description matching
    description_match = 0
    if resume_data.get('summary'):
        # Count matching keywords between resume and job
        resume_words = set(resume_data['summary'].lower().split())
        job_words = set(job['description'].lower().split())
        matching_words = len(resume_words & job_words)
        description_match = min(20, matching_words // 5)
    
    # Calculate total score
    score = min(100, skill_score + years_match + location_match + description_match)
    
    # Generate analysis
    analysis = f"Based on skill matching: {skill_score} points, "
    analysis += f"experience level: {years_match} points, "
    analysis += f"location match: {location_match} points, "
    analysis += f"description relevance: {description_match} points."
    
    return score, analysis, skill_matches


@resume_bp.route('/resume', methods=['GET'])
def resume_list():
    """View all resumes for logged-in user with ATS scores"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    resumes = Resume.get_by_user(user_id)
    
    # Add ATS scores and match status for each resume
    for resume in resumes:
        parsed = ResumeParsed.get_by_resume_id(resume['id'])
        resume['parsed'] = parsed
        resume['ats_score'] = 0  # Default
        
        # Get average score across all jobs
        scores = ResumeScore.get_by_resume(resume['id'])
        if scores:
            resume['ats_score'] = sum(s['score'] for s in scores) / len(scores)
            resume['match_status'] = 'High Match' if resume['ats_score'] >= 80 else 'Medium Match' if resume['ats_score'] >= 60 else 'Low Match'
        else:
            resume['match_status'] = 'Not Scored'
    
    return render_template('jobseeker/resume_list.html', resumes=resumes)


@resume_bp.route('/resume/<int:resume_id>/view', methods=['GET'])
def view_resume(resume_id):
    """View a specific resume with parsed ATS sections"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    resume = Resume.get_by_id(resume_id)
    
    if not resume or resume['user_id'] != session['user_id']:
        return redirect(url_for('resume.resume_list'))
    
    parsed = ResumeParsed.get_by_resume_id(resume_id)
    resume_content = json.loads(resume['content']) if resume['content'] else {}
    
    # Get ATS scores for this resume
    scores = ResumeScore.get_by_resume(resume_id)
    ats_scores = [{'job_title': Job.get_by_id(s['job_id'])['title'], 'score': s['score'], 'analysis': s['match_analysis']} for s in scores if Job.get_by_id(s['job_id'])]
    
    return render_template('jobseeker/resume_view.html', 
                         resume=resume, 
                         parsed=parsed,
                         content=resume_content,
                         ats_scores=ats_scores)


@resume_bp.route('/resume/<int:resume_id>/match', methods=['GET'])
def match_resume_to_jobs(resume_id):
    """Show matched jobs for a specific resume."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    resume = Resume.get_by_id(resume_id)
    if not resume or resume['user_id'] != user_id:
        return redirect(url_for('resume.resume_list'))

    parsed = ResumeParsed.get_by_resume_id(resume_id)
    if not parsed:
        return redirect(url_for('resume.view_resume', resume_id=resume_id))

    jobs = Job.get_all() or []
    matches = []

    for job in jobs:
        score, analysis, skill_matches = calculate_resume_score(parsed, job)
        matches.append({
            'job': job,
            'score': score,
            'analysis': analysis,
            'skill_matches': skill_matches,
            'missing_keywords': [],
            'improvements': []
        })

    matches.sort(key=lambda item: item['score'], reverse=True)
    resume['parsed_data'] = parsed

    return render_template('jobseeker/resume_matches.html', resume=resume, matches=matches)


@resume_bp.route('/resume/<int:resume_id>/edit', methods=['GET', 'POST'])
def edit_resume(resume_id):
    """Edit an existing resume"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    resume = Resume.get_by_id(resume_id)
    
    if not resume or resume['user_id'] != session['user_id']:
        return redirect(url_for('resume.resume_list'))
    
    if request.method == 'POST':
        data = request.get_json()
        
        # Update resume
        Resume.update(
            resume_id=resume_id,
            title=data.get('title', 'My Resume'),
            content=json.dumps(data)
        )
        
        # Update parsed data
        parsed_data = {
            'name': data.get('fullName', ''),
            'email': data.get('email', ''),
            'phone': data.get('phone', ''),
            'location': data.get('location', ''),
            'summary': data.get('summary', ''),
            'skills': data.get('skills', []),
            'experience': data.get('experience', []),
            'education': data.get('education', [])
        }
        
        ResumeParsed.update(resume_id=resume_id, **parsed_data)
        
        return jsonify({'success': True})
    
    resume_content = json.loads(resume['content']) if resume['content'] else {}
    parsed = ResumeParsed.get_by_resume_id(resume_id)
    
    return jsonify({'success': True, 'resume': resume_content})


# ================== RESUME BUILDER ROUTES (NEW SYSTEM) ==================

@resume_bp.route('/resume/builder', methods=['GET'])
def resume_builder():
    """Main resume builder page with template and form"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    user = User.get_by_id(user_id)
    
    # Try to load existing resume for this user, or create new
    existing_resume = Resume.get_latest_by_user(user_id)
    resume_data = {}
    
    if existing_resume and existing_resume.get('content'):
        try:
            resume_data = json.loads(existing_resume['content'])
        except:
            resume_data = {}
    
    # Pre-populate with user info
    if not resume_data.get('contact_info'):
        resume_data['contact_info'] = {
            'full_name': user.get('name', '') if user else '',
            'email': user.get('email', '') if user else '',
            'phone': '',
            'location': '',
            'linkedin': '',
            'website': ''
        }
    
    return render_template('jobseeker/resume_new_builder.html', 
                         initial_data=resume_data,
                         current_user=user)


@resume_bp.route('/resume/builder/preview_render', methods=['POST'])
def preview_render_template():
    """Render resume template with provided data for live preview"""
    try:
        data = request.get_json() or {}
        
        # Convert to ResumeData model
        resume = ResumeData.from_dict(data)
        
        # Validate and sanitize
        resume = ResumeValidator.sanitize_resume(resume)
        is_valid, errors = ResumeValidator.validate_resume(resume)
        
        if not is_valid:
            # Return partial render even with validation errors for live preview
            pass
        
        # Convert to dict for template
        resume_dict = resume.to_dict()
        
        # Render template
        html = render_template('components/resume_template_modern.html', 
                             resume=resume_dict)
        
        return html
    
    except Exception as e:
        print(f"Template render error: {str(e)}")
        return render_template('components/resume_template_modern.html', 
                             resume={
                                 'contact_info': {'full_name': 'Error rendering template'},
                                 'professional_summary': str(e)
                             }), 500


@resume_bp.route('/resume/builder/save', methods=['POST'])
def save_builder_resume():
    """Save resume data to database"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    try:
        data = request.get_json() or {}
        user_id = session['user_id']
        
        # Convert to ResumeData model
        resume = ResumeData.from_dict(data)
        
        # Validate and sanitize
        resume = ResumeValidator.sanitize_resume(resume)
        is_valid, errors = ResumeValidator.validate_resume(resume)
        
        if not is_valid:
            return jsonify({
                'success': False,
                'error': 'Validation errors: ' + ', '.join(errors)
            }), 400
        
        # Save to database
        resume_json = resume.to_json()
        resume_title = f"{resume.contact_info.full_name}'s Resume"
        
        # Check if user has existing resume
        existing = Resume.get_latest_by_user(user_id)
        
        if existing:
            # Update existing
            Resume.update(
                resume_id=existing['id'],
                title=resume_title,
                content=resume_json
            )
            resume_id = existing['id']
        else:
            # Create new
            resume_id = Resume.create(
                user_id=user_id,
                title=resume_title,
                content=resume_json
            )
        
        return jsonify({
            'success': True,
            'resume_id': resume_id,
            'message': 'Resume saved successfully'
        })
    
    except Exception as e:
        print(f"Save error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@resume_bp.route('/resume/builder/export_pdf', methods=['POST'])
def export_pdf_builder():
    """Export resume as PDF using pdfkit or reportlab fallback"""
    try:
        data = request.get_json() or {}
        
        # Convert to ResumeData model
        resume = ResumeData.from_dict(data)
        
        # Validate and sanitize
        resume = ResumeValidator.sanitize_resume(resume)
        is_valid, errors = ResumeValidator.validate_resume(resume)
        
        if not is_valid:
            return jsonify({
                'success': False,
                'error': 'Cannot export invalid resume'
            }), 400
        
        # Convert to dict for template
        resume_dict = resume.to_dict()
        
        # Render HTML template
        html_content = render_template('components/resume_template_modern.html', 
                                      resume=resume_dict)
        
        # Add CSS to HTML
        with open(os.path.join(current_app.root_path, 'static', 'resume_template.css'), 'r') as f:
            css_content = f.read()
        
        full_html = f"""
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                {css_content}
            </style>
        </head>
        <body>
            {html_content}
        </body>
        </html>
        """
        
        # Generate PDF from HTML
        pdf_options = {
            'page-size': 'Letter',
            'margin-top': '0.4in',
            'margin-right': '0.4in',
            'margin-bottom': '0.4in',
            'margin-left': '0.4in',
            'encoding': 'UTF-8',
            'no-outline': None,
            'enable-local-file-access': None
        }

        pdf_data = None
        pdf_error = None

        if HAS_PDFKIT:
            try:
                pdf_data = pdfkit.from_string(full_html, False, options=pdf_options)
            except Exception as pdf_err:
                pdf_error = str(pdf_err)
                print(f"pdfkit error: {pdf_error}")

        if not pdf_data:
            try:
                buffer = BytesIO()
                doc = SimpleDocTemplate(
                    buffer,
                    pagesize=letter,
                    rightMargin=0.4 * inch,
                    leftMargin=0.4 * inch,
                    topMargin=0.4 * inch,
                    bottomMargin=0.4 * inch,
                )
                styles = getSampleStyleSheet()
                flowables = []

                name = resume_dict.get('contact_info', {}).get('full_name', 'Resume')
                headline = resume_dict.get('contact_info', {}).get('headline', '')
                summary = resume_dict.get('professional_summary', '')

                flowables.append(Paragraph(name, styles['Title']))
                if headline:
                    flowables.append(Paragraph(headline, styles['Heading3']))
                flowables.append(Spacer(1, 0.2 * inch))

                if summary:
                    flowables.append(Paragraph('Professional Summary', styles['Heading4']))
                    flowables.append(Paragraph(summary.replace('\n', '<br />'), styles['BodyText']))
                    flowables.append(Spacer(1, 0.2 * inch))

                for section_label in ['experience', 'education', 'skills', 'certifications']:
                    section = resume_dict.get(section_label, [])
                    if section:
                        heading = section_label.replace('_', ' ').title()
                        flowables.append(Paragraph(heading, styles['Heading4']))
                        for item in section:
                            if isinstance(item, dict):
                                title = item.get('title') or item.get('degree') or item.get('name', '')
                                subtitle = item.get('company') or item.get('institution', '') or item.get('organization', '')
                                dates = item.get('dates', '')
                                details = item.get('details', '') or item.get('description', '')
                                line = f"<b>{title}</b>"
                                if subtitle:
                                    line += f" &#8211; {subtitle}"
                                if dates:
                                    line += f" (<i>{dates}</i>)"
                                flowables.append(Paragraph(line, styles['BodyText']))
                                if details:
                                    flowables.append(Paragraph(details.replace('\n', '<br />'), styles['BodyText']))
                                flowables.append(Spacer(1, 0.1 * inch))
                        flowables.append(Spacer(1, 0.2 * inch))

                doc.build(flowables)
                buffer.seek(0)
                pdf_data = buffer.read()
            except Exception as reportlab_err:
                pdf_error = str(reportlab_err)
                print(f"reportlab fallback error: {pdf_error}")

        if not pdf_data:
            error_message = 'PDF generation failed. Install wkhtmltopdf or retry later.'
            if pdf_error:
                error_message += f' ({pdf_error})'
            return jsonify({
                'success': False,
                'error': error_message
            }), 500

        # Return PDF as file download
        filename = f"{resume.contact_info.full_name.replace(' ', '_')}_Resume.pdf"
        
        return send_file(
            BytesIO(pdf_data),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        print(f"Export PDF error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@resume_bp.route('/resume/upload', methods=['GET', 'POST'])
def upload_resume():
    """Upload and parse PDF resume"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    
    if request.method == 'POST':
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'})
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'})
        
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': 'File type not allowed'})
        
        if len(file.read()) > MAX_FILE_SIZE:
            return jsonify({'success': False, 'error': 'File size exceeds limit'})
        
        file.seek(0)
        
        filename = secure_filename(f"{user_id}_{datetime.now().timestamp()}_{file.filename}")
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        
        try:
            file.save(file_path)
            
            # Extract text from PDF
            text = extract_text_from_pdf(file_path)
            if not text:
                if os.path.exists(file_path):
                    os.remove(file_path)
                return jsonify({'success': False, 'error': 'Could not extract text from file'})
            
            template_valid, validation_message = validate_official_template_text(text)
            if not template_valid:
                if os.path.exists(file_path):
                    os.remove(file_path)
                return jsonify({'success': False, 'error': 'Unsupported resume format. Please upload resumes created using the official template.'})
            
            parsed_data = parse_official_resume_text(text)
            
            resume_id = Resume.create(
                user_id=user_id,
                title=f"Official Resume - {datetime.now().strftime('%B %Y')}",
                content=json.dumps(parsed_data),
                file_path=file_path,
                file_type='pdf',
                parsed_data=parsed_data,
                certifications=parsed_data.get('certifications', [])
            )
            
            ResumeParsed.create(
                resume_id=resume_id,
                name=parsed_data.get('name', ''),
                email=parsed_data.get('email', ''),
                phone=parsed_data.get('phone', ''),
                location=parsed_data.get('address', ''),
                summary=parsed_data.get('summary', ''),
                skills=json.dumps(parsed_data.get('skills', [])),
                experience=json.dumps(parsed_data.get('experience', [])),
                education=json.dumps(parsed_data.get('education', [])),
                certifications=json.dumps(parsed_data.get('certifications', [])),
                keywords=json.dumps(parsed_data.get('skills', []))
            )
            
            ats_analysis = calculate_overall_ats_score(parsed_data)
            try:
                Resume.update(
                    resume_id=resume_id,
                    ats_score=ats_analysis.get('overall_score', 0),
                    ai_suggestions=ats_analysis.get('suggestions', []),
                    missing_keywords=ats_analysis.get('missing_keywords', [])
                )
            except Exception:
                pass
            
            return jsonify({'success': True, 'resume_id': resume_id, 'parsed_data': parsed_data})
        
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    return render_template('jobseeker/resume_upload.html')


@resume_bp.route('/resume/template', methods=['GET'])
def official_resume_template():
    """Show the official resume template layout."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    return render_template('jobseeker/official_resume_template.html')


@resume_bp.route('/resume/template/download', methods=['GET'])
def resume_template_download():
    """Download the official resume template as PDF."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    # Sample data for the template
    sample_data = {
        'name': 'AVERY DAVIS',
        'address': 'San Francisco, CA',
        'phone': '(555) 123-4567',
        'email': 'avery.davis@email.com',
        'linkedin': 'linkedin.com/in/averydavis',
        'summary': 'Results-driven software engineer with over 5 years of experience in building scalable web applications. Passionate about clean code, user experience, and modern front-end frameworks. Proven track record of improving application performance and leading cross-functional teams to deliver high-impact products.',
        'experience': [
            {
                'title': 'Senior Frontend Engineer',
                'company': 'Tech Solutions Inc.',
                'start': '2021',
                'end': 'Present',
                'description': '• Led the migration of a monolithic frontend to a micro-frontend architecture, resulting in a 30% increase in development velocity.\n• Optimized application bundle sizes by 40% through code splitting and tree shaking techniques.\n• Mentored junior developers and conducted code reviews to ensure maintainability and high code quality.'
            },
            {
                'title': 'Frontend Developer',
                'company': 'Creative Web Agency',
                'start': '2018',
                'end': '2021',
                'description': '• Developed responsive user interfaces for diverse clients using React, TypeScript, and Tailwind CSS.\n• Collaborated closely with UI/UX designers to implement pixel-perfect, accessible designs.\n• Reduced page load times by 20% by implementing performance best practices and image optimizations.'
            }
        ],
        'education': [
            {
                'degree': 'Bachelor of Science in Computer Science',
                'school': 'University of California, Berkeley',
                'year': '2018'
            }
        ],
        'skills': [
            'JavaScript (ES6+)',
            'TypeScript',
            'HTML5',
            'CSS3',
            'Python',
            'React',
            'Vue.js',
            'Next.js',
            'Node.js',
            'Express',
            'Git',
            'Docker',
            'AWS',
            'Figma',
            'Webpack'
        ],
        'projects': [
            {
                'title': 'Student Portal Redesign',
                'description': 'Designed and launched a responsive student portal that improved course registration efficiency by 25% and reduced support requests by 15%. Technologies: React, Flask, PostgreSQL.'
            }
        ],
        'certifications': [
            'AWS Certified Solutions Architect – Associate',
            'Meta Front-End Developer Professional Certificate'
        ]
    }

    import tempfile
    import os
    from flask import send_file
    from io import BytesIO

    # Generate PDF to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
        temp_path = temp_file.name

    try:
        generate_official_resume_pdf(sample_data, temp_path)
        # Read the file into memory
        with open(temp_path, 'rb') as f:
            pdf_data = f.read()
        # Send the data
        return send_file(BytesIO(pdf_data), as_attachment=True, download_name='official_resume_template.pdf', mimetype='application/pdf')
    finally:
        # Clean up temp file
        if os.path.exists(temp_path):
            os.unlink(temp_path)


@resume_bp.route('/resume/<int:resume_id>/delete', methods=['POST'])
def delete_resume(resume_id):
    """Delete a resume"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    resume = Resume.get_by_id(resume_id)
    
    if not resume or resume['user_id'] != session['user_id']:
        return jsonify({'success': False, 'error': 'Unauthorized'})
    
    # Delete file if exists
    if resume['file_path'] and os.path.exists(resume['file_path']):
        try:
            os.remove(resume['file_path'])
        except:
            pass
    
    Resume.delete(resume_id)
    return jsonify({'success': True})


@resume_bp.route('/resume/<int:resume_id>/primary', methods=['POST'])
def set_primary_resume(resume_id):
    """Set resume as primary"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    resume = Resume.get_by_id(resume_id)
    
    if not resume or resume['user_id'] != user_id:
        return jsonify({'success': False, 'error': 'Unauthorized'})
    
    Resume.set_as_primary(user_id, resume_id)
    return jsonify({'success': True})


@resume_bp.route('/job/<int:job_id>/top-resumes', methods=['GET'])
def get_top_resumes(job_id):
    """Get top matching resumes for a job"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user = User.get_by_id(session['user_id'])
    
    # Only employers and admins can view this
    if user['role'] not in ['employer', 'admin']:
        return jsonify({'success': False, 'error': 'Unauthorized'})
    
    job = Job.get_by_id(job_id)
    if not job:
        return jsonify({'success': False, 'error': 'Job not found'})
    
    top_matches = ResumeScore.get_top_matches(job_id, limit=10)
    
    return jsonify({'success': True, 'matches': top_matches})


@resume_bp.route('/resume/<int:resume_id>/score/<int:job_id>', methods=['GET', 'POST'])
def score_resume(resume_id, job_id):
    """Calculate resume score for a specific job"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    resume = Resume.get_by_id(resume_id)
    job = Job.get_by_id(job_id)
    
    if not resume or not job:
        return jsonify({'success': False, 'error': 'Resume or job not found'})
    
    # Check if score already exists
    existing_score = ResumeScore.get_by_resume_and_job(resume_id, job_id)
    
    if existing_score:
        return jsonify({
            'success': True,
            'score': existing_score['score'],
            'analysis': existing_score['match_analysis'],
            'skill_matches': existing_score['skill_matches']
        })
    
    # Get parsed resume data
    parsed = ResumeParsed.get_by_resume_id(resume_id)
    
    if not parsed:
        return jsonify({'success': False, 'error': 'Resume data not found'})
    
    # Calculate score
    score, analysis, skill_matches = calculate_resume_score(parsed, job)
    
    # Store score
    ResumeScore.create(
        resume_id=resume_id,
        job_id=job_id,
        score=score,
        match_analysis=analysis,
        skill_matches=skill_matches
    )
    
    return jsonify({
        'success': True,
        'score': score,
        'analysis': analysis,
        'skill_matches': skill_matches
    })


@resume_bp.route('/resume/match/<int:job_id>', methods=['GET'])
def match_resume_to_job(job_id):
    """Get ATS score for user's primary resume against a specific job"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    job = Job.get_by_id(job_id)
    
    if not job:
        return jsonify({'success': False, 'error': 'Job not found'})
    
    # Get user's primary resume
    primary_resume = Resume.get_primary(user_id)
    if not primary_resume:
        return jsonify({'success': False, 'error': 'No primary resume found'})
    
    # Get parsed data
    parsed = ResumeParsed.get_by_resume_id(primary_resume['id'])
    if not parsed:
        return jsonify({'success': False, 'error': 'Resume not parsed'})
    
    # Calculate ATS score
    score, analysis, skill_matches = calculate_resume_score(parsed, job)
    
    # Store score
    ResumeScore.create(
        resume_id=primary_resume['id'],
        job_id=job_id,
        score=score,
        match_analysis=analysis,
        skill_matches=skill_matches
    )
    
    return jsonify({
        'success': True,
        'score': score,
        'analysis': analysis,
        'skill_matches': skill_matches,
        'job': job,
        'resume': primary_resume
    })


@resume_bp.route('/resume/report/<int:resume_id>', methods=['GET'])
def download_ats_report(resume_id):
    """Generate and download ATS PDF report"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    resume = Resume.get_by_id(resume_id)
    if not resume or resume['user_id'] != session['user_id']:
        return redirect(url_for('resume.resume_list'))
    
    parsed = ResumeParsed.get_by_resume_id(resume_id)
    if not parsed:
        return redirect(url_for('resume.resume_list'))
    
    # Create PDF report
    filename = f"ATS_Report_{resume_id}.pdf"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    
    doc = SimpleDocTemplate(filepath, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title = Paragraph(f"ATS Resume Analysis Report", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 12))
    
    # Resume Info
    info = f"""
    <b>Name:</b> {parsed.get('name', 'N/A')}<br/>
    <b>Email:</b> {parsed.get('email', 'N/A')}<br/>
    <b>Phone:</b> {parsed.get('phone', 'N/A')}<br/>
    <b>Location:</b> {parsed.get('location', 'N/A')}<br/>
    """
    story.append(Paragraph(info, styles['Normal']))
    story.append(Spacer(1, 12))
    
    # Skills
    skills_text = f"<b>Skills:</b> {', '.join(parsed.get('skills', []))}"
    story.append(Paragraph(skills_text, styles['Normal']))
    story.append(Spacer(1, 12))
    
    # Experience
    exp_text = "<b>Work Experience:</b><br/>"
    for exp in parsed.get('experience', []):
        exp_text += f"- {exp.get('job_title', '')} at {exp.get('company', '')} ({exp.get('duration', '')})<br/>"
    story.append(Paragraph(exp_text, styles['Normal']))
    story.append(Spacer(1, 12))
    
    # Education
    edu_text = "<b>Education:</b><br/>"
    for edu in parsed.get('education', []):
        edu_text += f"- {edu.get('degree', '')} from {edu.get('institution', '')} ({edu.get('year', '')})<br/>"
    story.append(Paragraph(edu_text, styles['Normal']))
    
    doc.build(story)
    
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)
