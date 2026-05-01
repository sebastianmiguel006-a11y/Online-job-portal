from models.db import get_db_connection

class Application:

    @staticmethod
    def get_db_connection():
        return get_db_connection()

    @staticmethod
    def create(job_id, seeker_id, resume, status):
        conn = Application.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO application (job_id, seeker_id, resume, status) VALUES (%s, %s, %s, %s)",
                      (job_id, seeker_id, resume, status))
        conn.commit()
        cursor.close()
        conn.close()

    @staticmethod
    def get_by_id(app_id):
        conn = Application.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM application WHERE id = %s", (app_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_all():
        conn = Application.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM application")
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_by_seeker(seeker_id):
        conn = Application.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM application WHERE seeker_id = %s", (seeker_id,))
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def apply_for_job(job_id, seeker_id, resume):
        conn = Application.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO application (job_id, seeker_id, resume, status) VALUES (%s, %s, %s, 'pending')",
                      (job_id, seeker_id, resume))
        conn.commit()
        cursor.close()
        conn.close()

    @staticmethod
    def get_by_user_and_job(user_id, job_id):
        """Check if user has already applied for a job"""
        conn = Application.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM application WHERE seeker_id = %s AND job_id = %s LIMIT 1", (user_id, job_id))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result

