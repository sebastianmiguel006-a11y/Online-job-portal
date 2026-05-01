from models.db import get_db_connection

class Job:

    @staticmethod
    def get_db_connection():
        return get_db_connection()

    @staticmethod
    def create(title, description, salary, location, experience, employer_id):
        conn = Job.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO job (title, description, salary, location, experience, employer_id) VALUES (%s, %s, %s, %s, %s, %s)",
                      (title, description, salary, location, experience, employer_id))
        conn.commit()
        cursor.close()
        conn.close()

    @staticmethod
    def get_by_id(job_id):
        conn = Job.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM job WHERE id = %s", (job_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_all():
        conn = Job.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM job")
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_by_location(location):
        conn = Job.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM job WHERE location = %s", (location,))
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def search_jobs(title=None, location=None, salary_min=None):
        conn = Job.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        query = "SELECT * FROM job WHERE 1=1"
        params = []
        
        if title:
            query += " AND title LIKE %s"
            params.append(f"%{title}%")
        
        if location:
            query += " AND location LIKE %s"
            params.append(f"%{location}%")
        
        if salary_min:
            query += " AND salary >= %s"
            params.append(salary_min)
        
        cursor.execute(query, params)
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result

