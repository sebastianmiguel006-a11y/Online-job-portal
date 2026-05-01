from flask import Blueprint, render_template, request, jsonify, redirect, url_for, session
from models.job_model import Job
from models.resume_model import ResumeParsed
from models.search_model import SavedJob, JobRecommendation
from models.user_model import User
import json

search_bp = Blueprint('search', __name__)

def calculate_job_match_score(resume_data, job):
    """Calculate how well a job matches a resume"""
    if not resume_data:
        return 0
    
    score = 0
    
    # Skill matching
    resume_skills = set([s.lower() for s in resume_data.get('skills', [])])
    job_text = (job['title'] + ' ' + job['description']).lower()
    
    matched_skills = sum(1 for skill in resume_skills if skill in job_text)
    skill_score = min(40, matched_skills * 10)
    
    # Experience matching
    import re
    years_pattern = r'(\d+)\s*[\+]?\s*years'
    
    resume_years = re.findall(years_pattern, resume_data.get('summary', ''), re.IGNORECASE)
    job_years = re.findall(years_pattern, job['description'], re.IGNORECASE)
    
    experience_score = 0
    if resume_years and job_years:
        resume_exp = int(resume_years[0])
        job_exp = int(job_years[0])
        if resume_exp >= job_exp:
            experience_score = 30
        elif resume_exp >= (job_exp * 0.7):
            experience_score = 20
        else:
            experience_score = 10
    else:
        experience_score = 15
    
    # Location matching
    location_score = 0
    if resume_data.get('location') and job.get('location'):
        if resume_data['location'].lower() in job['location'].lower():
            location_score = 20
    else:
        location_score = 10
    
    # Summary/description match
    description_score = 0
    if resume_data.get('summary'):
        resume_words = set(str(resume_data['summary']).lower().split())
        job_words = set(job['description'].lower().split())
        matching_words = len(resume_words & job_words)
        description_score = min(10, matching_words // 10)
    
    score = skill_score + experience_score + location_score + description_score
    return min(100, score)


def _get_filtered_jobs():
    keyword = request.args.get('keyword', '').strip()
    min_salary = request.args.get('min_salary', '').strip()
    max_salary = request.args.get('max_salary', '').strip()
    location = request.args.get('location', '').strip()
    experience = request.args.get('experience', '').strip()
    sort_by = request.args.get('sort', 'recent')

    filtered_jobs = Job.get_all()

    if keyword:
        keyword_lower = keyword.lower()
        filtered_jobs = [
            job for job in filtered_jobs
            if keyword_lower in job['title'].lower() or
               keyword_lower in job['description'].lower()
        ]

    if location:
        location_lower = location.lower()
        filtered_jobs = [
            job for job in filtered_jobs
            if location_lower in job['location'].lower()
        ]

    if experience:
        try:
            exp_level = int(experience)
            filtered_jobs = [
                job for job in filtered_jobs
                if int(job['experience']) <= exp_level
            ]
        except ValueError:
            pass

    if min_salary:
        try:
            min_val = float(min_salary)
            filtered_jobs = [
                job for job in filtered_jobs
                if float(job['salary'].replace('$', '').replace(',', '')) >= min_val
            ]
        except ValueError:
            pass

    if max_salary:
        try:
            max_val = float(max_salary)
            filtered_jobs = [
                job for job in filtered_jobs
                if float(job['salary'].replace('$', '').replace(',', '')) <= max_val
            ]
        except ValueError:
            pass

    if sort_by == 'salary_high':
        filtered_jobs.sort(
            key=lambda x: float(x['salary'].replace('$', '').replace(',', '')),
            reverse=True
        )
    elif sort_by == 'salary_low':
        filtered_jobs.sort(
            key=lambda x: float(x['salary'].replace('$', '').replace(',', ''))
        )
    elif sort_by == 'experience':
        filtered_jobs.sort(
            key=lambda x: int(x['experience']),
            reverse=True
        )

    saved_job_ids = []
    if 'user_id' in session:
        saved_jobs = SavedJob.get_saved_jobs(session['user_id'])
        saved_job_ids = [job['id'] for job in saved_jobs]

    for job in filtered_jobs:
        job['is_saved'] = job['id'] in saved_job_ids

    return filtered_jobs


@search_bp.route('/search', methods=['GET'])
def search_jobs():
    """Advanced job search with filters"""

    page_size = 8
    page = request.args.get('page', '1')
    try:
        page = max(1, int(page))
    except ValueError:
        page = 1

    filtered_jobs = _get_filtered_jobs()
    total_count = len(filtered_jobs)
    all_count = len(Job.get_all())

    start = (page - 1) * page_size
    end = start + page_size
    page_jobs = filtered_jobs[start:end]

    if request.args.get('ajax') == '1':
        jobs_json = [
            {
                'id': job['id'],
                'title': job['title'],
                'location': job['location'],
                'salary': job['salary'],
                'experience': job['experience'],
                'description': job['description'][:200] + '...',
                'is_saved': job['is_saved']
            }
            for job in page_jobs
        ]
        return jsonify({
            'jobs': jobs_json,
            'has_more': end < total_count,
            'next_page': page + 1
        })

    return render_template(
        'jobseeker/search.html',
        jobs=page_jobs,
        total_count=total_count,
        all_count=all_count,
        keyword=request.args.get('keyword', '').strip(),
        min_salary=request.args.get('min_salary', '').strip(),
        max_salary=request.args.get('max_salary', '').strip(),
        location=request.args.get('location', '').strip(),
        experience=request.args.get('experience', '').strip(),
        sort_by=request.args.get('sort', 'recent'),
        page_size=page_size,
        current_page=page
    )


@search_bp.route('/recommended-jobs', methods=['GET'])
def recommended_jobs():
    """Get job recommendations for logged-in user"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    
    # Get user's resume data
    from models.resume_model import Resume
    primary_resume = Resume.get_primary(user_id)
    
    if not primary_resume:
        # No primary resume, show popular jobs instead
        all_jobs = Job.get_all()
        recommendations = all_jobs[:10]
    else:
        parsed = ResumeParsed.get_by_resume_id(primary_resume['id'])
        all_jobs = Job.get_all()
        
        # Calculate match scores
        job_scores = []
        for job in all_jobs:
            score = calculate_job_match_score(parsed, job)
            job_scores.append({
                'job': job,
                'score': score,
                'reason': generate_recommendation_reason(parsed, job, score)
            })
        
        # Sort by score
        job_scores.sort(key=lambda x: x['score'], reverse=True)
        recommendations = job_scores[:10]
        
        # Save recommendations to database
        for rec in recommendations:
            JobRecommendation.create(
                user_id=user_id,
                job_id=rec['job']['id'],
                score=rec['score'],
                reason=rec['reason']
            )
    
    # Check saved jobs
    saved_job_ids = []
    saved_jobs = SavedJob.get_saved_jobs(user_id)
    saved_job_ids = [job['id'] for job in saved_jobs]
    
    for rec in recommendations:
        if isinstance(rec, dict) and 'job' in rec:
            rec['job']['is_saved'] = rec['job']['id'] in saved_job_ids
        else:
            rec['is_saved'] = rec['id'] in saved_job_ids
    
    return render_template(
        'jobseeker/recommended.html',
        recommendations=recommendations
    )


def generate_recommendation_reason(resume_data, job, score):
    """Generate a reason for the recommendation"""
    reasons = []
    
    # Check skill match
    resume_skills = set([s.lower() for s in resume_data.get('skills', [])])
    job_text = (job['title'] + ' ' + job['description']).lower()
    matched_skills = [skill for skill in resume_skills if skill in job_text]
    
    if matched_skills:
        reasons.append(f"Your {', '.join(matched_skills[:2])} skills match")
    
    # Check experience
    import re
    years_pattern = r'(\d+)\s*[\+]?\s*years'
    
    resume_years = re.findall(years_pattern, resume_data.get('summary', ''), re.IGNORECASE)
    job_years = re.findall(years_pattern, job['description'], re.IGNORECASE)
    
    if resume_years and job_years:
        resume_exp = int(resume_years[0])
        job_exp = int(job_years[0])
        if resume_exp >= job_exp:
            reasons.append("Your experience level matches")
    
    # Check location
    if resume_data.get('location') and job.get('location'):
        if resume_data['location'].lower() in job['location'].lower():
            reasons.append(f"Based in {job['location']}")
    
    if not reasons:
        reasons = [f"{score}% match with your profile"]
    
    return " • ".join(reasons)


@search_bp.route('/job/<int:job_id>/save', methods=['POST'])
def save_job(job_id):
    """Save a job"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not logged in'})
    
    user_id = session['user_id']
    
    if SavedJob.save_job(user_id, job_id):
        return jsonify({'success': True, 'message': 'Job saved'})
    else:
        return jsonify({'success': False, 'error': 'Failed to save job'})


@search_bp.route('/job/<int:job_id>/unsave', methods=['POST'])
def unsave_job(job_id):
    """Unsave a job"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not logged in'})
    
    user_id = session['user_id']
    
    if SavedJob.unsave_job(user_id, job_id):
        return jsonify({'success': True, 'message': 'Job removed from saved'})
    else:
        return jsonify({'success': False, 'error': 'Failed to unsave job'})


@search_bp.route('/saved-jobs', methods=['GET'])
def saved_jobs():
    """View all saved jobs"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    jobs = SavedJob.get_saved_jobs(user_id)
    
    return render_template(
        'jobseeker/saved_jobs.html',
        jobs=jobs,
        total_saved=len(jobs)
    )


@search_bp.route('/job/<int:job_id>/check-saved', methods=['GET'])
def check_saved(job_id):
    """Check if job is saved"""
    if 'user_id' not in session:
        return jsonify({'saved': False})
    
    user_id = session['user_id']
    is_saved = SavedJob.is_saved(user_id, job_id)
    
    return jsonify({'saved': is_saved})
