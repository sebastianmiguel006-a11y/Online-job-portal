from models.db import get_db_connection
from mysql.connector import Error
from datetime import datetime
import json

class SavedJob:
    """Model for saving jobs by job seekers"""

    @staticmethod
    def get_db_connection():
        return get_db_connection()

    @staticmethod
    def save_job(user_id, job_id):
        """Save a job for a user"""
        conn = SavedJob.get_db_connection()
        if not conn:
            return False
        
        cursor = conn.cursor()
        saved_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            cursor.execute("""
                INSERT INTO saved_job (user_id, job_id, saved_at)
                VALUES (%s, %s, %s)
            """, (user_id, job_id, saved_at))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Error:
            cursor.close()
            conn.close()
            return False

    @staticmethod
    def unsave_job(user_id, job_id):
        """Remove a saved job"""
        conn = SavedJob.get_db_connection()
        if not conn:
            return False
        
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                DELETE FROM saved_job 
                WHERE user_id = %s AND job_id = %s
            """, (user_id, job_id))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Error:
            cursor.close()
            conn.close()
            return False

    @staticmethod
    def is_saved(user_id, job_id):
        """Check if a job is saved by the user"""
        conn = SavedJob.get_db_connection()
        if not conn:
            return False
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT id FROM saved_job 
            WHERE user_id = %s AND job_id = %s
        """, (user_id, job_id))
        
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        return result is not None

    @staticmethod
    def get_saved_jobs(user_id):
        """Get all saved jobs for a user"""
        conn = SavedJob.get_db_connection()
        if not conn:
            return []
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT j.*, sj.saved_at
            FROM saved_job sj
            JOIN job j ON sj.job_id = j.id
            WHERE sj.user_id = %s
            ORDER BY sj.saved_at DESC
        """, (user_id,))
        
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return result

    @staticmethod
    def get_saved_count(user_id):
        """Get count of saved jobs"""
        conn = SavedJob.get_db_connection()
        if not conn:
            return 0
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT COUNT(*) as count FROM saved_job 
            WHERE user_id = %s
        """, (user_id,))
        
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        return result['count'] if result else 0


class JobRecommendation:
    """Model for job recommendations"""

    @staticmethod
    def get_db_connection():
        return get_db_connection()

    @staticmethod
    def create(user_id, job_id, score, reason):
        """Create a job recommendation"""
        conn = JobRecommendation.get_db_connection()
        if not conn:
            return False
        
        cursor = conn.cursor()
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            cursor.execute("""
                INSERT INTO job_recommendation (user_id, job_id, score, reason, created_at)
                VALUES (%s, %s, %s, %s, %s)
            """, (user_id, job_id, score, reason, created_at))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Error:
            cursor.close()
            conn.close()
            return False

    @staticmethod
    def get_recommendations(user_id, limit=10):
        """Get job recommendations for a user"""
        conn = JobRecommendation.get_db_connection()
        if not conn:
            return []
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT j.*, jr.score, jr.reason, jr.created_at as recommended_at
            FROM job_recommendation jr
            JOIN job j ON jr.job_id = j.id
            WHERE jr.user_id = %s
            ORDER BY jr.score DESC, jr.created_at DESC
            LIMIT %s
        """, (user_id, limit))
        
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return result

    @staticmethod
    def clear_old_recommendations(user_id, days=30):
        """Clear recommendations older than specified days"""
        conn = JobRecommendation.get_db_connection()
        if not conn:
            return False
        
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                DELETE FROM job_recommendation 
                WHERE user_id = %s AND created_at < DATE_SUB(NOW(), INTERVAL %s DAY)
            """, (user_id, days))
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except Error:
            cursor.close()
            conn.close()
            return False
