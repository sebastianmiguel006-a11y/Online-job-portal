from models.db import get_db_connection
from datetime import datetime
import json

class Resume:

    @staticmethod
    def get_db_connection():
        from models.db import get_db_connection as db_conn
        return db_conn()

    @staticmethod
    def create(user_id, title, content, file_path=None, file_type=None, parsed_data=None, certifications=None):
        """Create a new resume"""
        conn = Resume.get_db_connection()
        cursor = conn.cursor()
        
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Convert parsed_data and certifications to JSON strings
        parsed_data_json = json.dumps(parsed_data) if parsed_data else None
        certifications_json = json.dumps(certifications) if certifications else None
        
        cursor.execute("""
            INSERT INTO resume (user_id, title, content, file_path, file_type, parsed_data, certifications, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (user_id, title, content, file_path, file_type, parsed_data_json, certifications_json, created_at, created_at))
        
        conn.commit()
        resume_id = cursor.lastrowid
        cursor.close()
        conn.close()
        
        return resume_id

    @staticmethod
    def get_by_id(resume_id):
        """Get resume by ID"""
        conn = Resume.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM resume WHERE id = %s", (resume_id,))
        result = cursor.fetchone()
        
        if result:
            # Parse JSON fields
            if result.get('parsed_data'):
                try:
                    result['parsed_data'] = json.loads(result['parsed_data'])
                except:
                    result['parsed_data'] = {}
            
            if result.get('certifications'):
                try:
                    result['certifications'] = json.loads(result['certifications'])
                except:
                    result['certifications'] = []
            
            if result.get('ai_suggestions'):
                try:
                    result['ai_suggestions'] = json.loads(result['ai_suggestions'])
                except:
                    result['ai_suggestions'] = {}
            
            if result.get('missing_keywords'):
                try:
                    result['missing_keywords'] = json.loads(result['missing_keywords'])
                except:
                    result['missing_keywords'] = []
        
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_by_user(user_id):
        """Get all resumes for a user"""
        conn = Resume.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM resume WHERE user_id = %s 
            ORDER BY created_at DESC
        """, (user_id,))
        result = cursor.fetchall()
        
        # Parse JSON fields
        for resume in result:
            if resume.get('parsed_data'):
                try:
                    resume['parsed_data'] = json.loads(resume['parsed_data'])
                except:
                    resume['parsed_data'] = {}
            
            if resume.get('certifications'):
                try:
                    resume['certifications'] = json.loads(resume['certifications'])
                except:
                    resume['certifications'] = []
            
            if resume.get('ai_suggestions'):
                try:
                    resume['ai_suggestions'] = json.loads(resume['ai_suggestions'])
                except:
                    resume['ai_suggestions'] = {}
            
            if resume.get('missing_keywords'):
                try:
                    resume['missing_keywords'] = json.loads(resume['missing_keywords'])
                except:
                    resume['missing_keywords'] = []
        
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_latest_by_user(user_id):
        """Get the most recently created resume for a user"""
        conn = Resume.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM resume WHERE user_id = %s ORDER BY created_at DESC LIMIT 1",
            (user_id,)
        )
        result = cursor.fetchone()

        if result:
            if result.get('parsed_data'):
                try:
                    result['parsed_data'] = json.loads(result['parsed_data'])
                except:
                    result['parsed_data'] = {}

            if result.get('certifications'):
                try:
                    result['certifications'] = json.loads(result['certifications'])
                except:
                    result['certifications'] = []

            if result.get('ai_suggestions'):
                try:
                    result['ai_suggestions'] = json.loads(result['ai_suggestions'])
                except:
                    result['ai_suggestions'] = {}

            if result.get('missing_keywords'):
                try:
                    result['missing_keywords'] = json.loads(result['missing_keywords'])
                except:
                    result['missing_keywords'] = []

        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_by_user_and_id(user_id, resume_id):
        """Get a specific resume for a user"""
        conn = Resume.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM resume WHERE user_id = %s AND id = %s
        """, (user_id, resume_id))
        result = cursor.fetchone()
        
        if result:
            # Parse JSON fields
            if result.get('parsed_data'):
                try:
                    result['parsed_data'] = json.loads(result['parsed_data'])
                except:
                    result['parsed_data'] = {}
            
            if result.get('certifications'):
                try:
                    result['certifications'] = json.loads(result['certifications'])
                except:
                    result['certifications'] = []
            
            if result.get('ai_suggestions'):
                try:
                    result['ai_suggestions'] = json.loads(result['ai_suggestions'])
                except:
                    result['ai_suggestions'] = {}
            
            if result.get('missing_keywords'):
                try:
                    result['missing_keywords'] = json.loads(result['missing_keywords'])
                except:
                    result['missing_keywords'] = []
        
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def update(resume_id, title=None, content=None, parsed_data=None, certifications=None, ats_score=None, ai_suggestions=None, missing_keywords=None):
        """Update resume content and ATS data"""
        conn = Resume.get_db_connection()
        cursor = conn.cursor()
        
        updated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Build dynamic update query
        update_fields = ["updated_at = %s"]
        values = [updated_at]
        
        if title is not None:
            update_fields.append("title = %s")
            values.append(title)
        
        if content is not None:
            update_fields.append("content = %s")
            values.append(content)
        
        if parsed_data is not None:
            update_fields.append("parsed_data = %s")
            values.append(json.dumps(parsed_data))
        
        if certifications is not None:
            update_fields.append("certifications = %s")
            values.append(json.dumps(certifications))
        
        if ats_score is not None:
            update_fields.append("ats_score = %s")
            values.append(ats_score)
        
        if ai_suggestions is not None:
            update_fields.append("ai_suggestions = %s")
            values.append(json.dumps(ai_suggestions))
        
        if missing_keywords is not None:
            update_fields.append("missing_keywords = %s")
            values.append(json.dumps(missing_keywords))
        
        values.append(resume_id)
        
        query = f"""
            UPDATE resume 
            SET {', '.join(update_fields)}
            WHERE id = %s
        """
        
        cursor.execute(query, values)
        conn.commit()
        cursor.close()
        conn.close()

    @staticmethod
    def delete(resume_id):
        """Delete a resume"""
        conn = Resume.get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM resume WHERE id = %s", (resume_id,))
        conn.commit()
        cursor.close()
        conn.close()

    @staticmethod
    def set_as_primary(user_id, resume_id):
        """Set a resume as the primary/active resume"""
        conn = Resume.get_db_connection()
        cursor = conn.cursor()
        
        # Remove primary status from all resumes for this user
        cursor.execute("UPDATE resume SET is_primary = 0 WHERE user_id = %s", (user_id,))
        
        # Set the selected resume as primary
        cursor.execute("UPDATE resume SET is_primary = 1 WHERE id = %s AND user_id = %s", 
                      (resume_id, user_id))
        
        conn.commit()
        cursor.close()
        conn.close()

    @staticmethod
    def get_primary(user_id):
        """Get the primary resume for a user"""
        conn = Resume.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM resume 
            WHERE user_id = %s AND is_primary = 1
            LIMIT 1
        """, (user_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result


class ResumeParsed:
    """Store parsed resume data"""

    @staticmethod
    def get_db_connection():
        return get_db_connection()

    @staticmethod
    def create(resume_id, name, email, phone, location, summary, skills, experience, education, certifications=None, keywords=None):
        """Store parsed resume data"""
        conn = ResumeParsed.get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO resume_parsed 
            (resume_id, name, email, phone, location, summary, skills, experience, education, certifications, keywords)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (resume_id, name, email, phone, location, summary, 
              json.dumps(skills), json.dumps(experience), json.dumps(education),
              json.dumps(certifications or []), json.dumps(keywords or [])))
        
        conn.commit()
        cursor.close()
        conn.close()

    @staticmethod
    def get_by_resume_id(resume_id):
        """Get parsed data for a resume"""
        conn = ResumeParsed.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM resume_parsed WHERE resume_id = %s", (resume_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if result:
            result['skills'] = json.loads(result['skills']) if result['skills'] else []
            result['experience'] = json.loads(result['experience']) if result['experience'] else []
            result['education'] = json.loads(result['education']) if result['education'] else []
            result['certifications'] = json.loads(result['certifications']) if result.get('certifications') else []
            result['keywords'] = json.loads(result['keywords']) if result.get('keywords') else []
        
        return result

    @staticmethod
    def update(resume_id, name, email, phone, location, summary, skills, experience, education, certifications=None, keywords=None):
        """Update parsed resume data"""
        conn = ResumeParsed.get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE resume_parsed 
            SET name = %s, email = %s, phone = %s, location = %s, 
                summary = %s, skills = %s, experience = %s, education = %s,
                certifications = %s, keywords = %s
            WHERE resume_id = %s
        """, (name, email, phone, location, summary, 
              json.dumps(skills), json.dumps(experience), json.dumps(education),
              json.dumps(certifications or []), json.dumps(keywords or []), resume_id))
        
        conn.commit()
        cursor.close()
        conn.close()


class ResumeScore:
    """Store resume scoring results"""

    @staticmethod
    def get_db_connection():
        return get_db_connection()

    @staticmethod
    def create(resume_id, job_id, score, match_analysis, skill_matches):
        """Store resume score for a job"""
        conn = ResumeScore.get_db_connection()
        cursor = conn.cursor()
        
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        cursor.execute("""
            INSERT INTO resume_score 
            (resume_id, job_id, score, match_analysis, skill_matches, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (resume_id, job_id, score, match_analysis, 
              json.dumps(skill_matches), created_at))
        
        conn.commit()
        cursor.close()
        conn.close()

    @staticmethod
    def get_by_resume_and_job(resume_id, job_id):
        """Get score for a specific resume-job pair"""
        conn = ResumeScore.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM resume_score 
            WHERE resume_id = %s AND job_id = %s
        """, (resume_id, job_id))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if result:
            result['skill_matches'] = json.loads(result['skill_matches']) if result['skill_matches'] else {}
        
        return result

    @staticmethod
    def get_top_matches(job_id, limit=10):
        """Get top matching resumes for a job"""
        conn = ResumeScore.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT rs.*, r.user_id, rp.name, rp.email
            FROM resume_score rs
            JOIN resume r ON rs.resume_id = r.id
            LEFT JOIN resume_parsed rp ON r.id = rp.resume_id
            WHERE rs.job_id = %s
            ORDER BY rs.score DESC
            LIMIT %s
        """, (job_id, limit))
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_by_resume(resume_id):
        """Get all scores for a resume"""
        conn = ResumeScore.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM resume_score 
            WHERE resume_id = %s
            ORDER BY created_at DESC
        """, (resume_id,))
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        
        for r in result:
            r['skill_matches'] = json.loads(r['skill_matches']) if r['skill_matches'] else {}
        
        return result
