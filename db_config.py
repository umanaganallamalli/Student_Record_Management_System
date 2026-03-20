import mysql.connector 
#Python library that connects Python to MySQL

def get_connection():
    return mysql.connector.connect(   #Send this value back to the place where the function was called.
        host="localhost",
        user="root",
        password="uma1234",
        database="project1"
    )

    