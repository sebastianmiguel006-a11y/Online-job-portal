from models.db import get_db_connection

class User:

    @staticmethod
    def get_db_connection():
        return get_db_connection()

    @staticmethod
    def create(name, email, password, role, mobile=None, province=None, city=None):
        conn = User.get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO user (name, email, password, role) VALUES (%s, %s, %s, %s)",
            (name, email, password, role)
        )
        conn.commit()
        cursor.close()
        conn.close()

    @staticmethod
    def get_by_email(email):
        conn = User.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM user WHERE email = %s", (email,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_by_id(user_id):
        conn = User.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM user WHERE id = %s", (user_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_all():
        conn = User.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM user")
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def update_profile(user_id, name, email):
        conn = User.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE user SET name = %s, email = %s WHERE id = %s",
                      (name, email, user_id))
        conn.commit()
        cursor.close()
        conn.close()

