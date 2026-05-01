from models.db import get_db_connection

class Message:

    @staticmethod
    def get_db_connection():
        return get_db_connection()

    @staticmethod
    def create(sender_id, receiver_id, content):
        conn = Message.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO message (sender_id, receiver_id, content) VALUES (%s, %s, %s)",
                      (sender_id, receiver_id, content))
        conn.commit()
        cursor.close()
        conn.close()

    @staticmethod
    def get_by_id(message_id):
        conn = Message.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM message WHERE id = %s", (message_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def get_all():
        conn = Message.get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM message")
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result

