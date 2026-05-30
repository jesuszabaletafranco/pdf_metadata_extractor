import sqlite3
import os
from datetime import datetime

def get_db_connection(db_path):
    """Establece y devuelve una conexión a la base de datos SQLite."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # Permite acceder a las columnas por nombre
    return conn

def init_db(db_path):
    """Inicializa la base de datos y crea la tabla si no existe."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pdf_metadata (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT UNIQUE,
            file_name TEXT,
            file_size_kb REAL,
            page_count INTEGER,
            title TEXT,
            author TEXT,
            subject TEXT,
            creator TEXT,
            producer TEXT,
            creation_date TEXT,
            modification_date TEXT,
            scan_date TEXT
        )
    """)
    
    conn.commit()
    conn.close()

def save_pdf_metadata(db_path, data):
    """
    Guarda o actualiza los metadatos de un PDF en la base de datos.
    data es un diccionario con las claves correspondientes a las columnas.
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    query = """
        INSERT INTO pdf_metadata (
            file_path, file_name, file_size_kb, page_count, title, 
            author, subject, creator, producer, creation_date, 
            modification_date, scan_date
        ) VALUES (
            :file_path, :file_name, :file_size_kb, :page_count, :title, 
            :author, :subject, :creator, :producer, :creation_date, 
            :modification_date, :scan_date
        )
        ON CONFLICT(file_path) DO UPDATE SET
            file_name = excluded.file_name,
            file_size_kb = excluded.file_size_kb,
            page_count = excluded.page_count,
            title = excluded.title,
            author = excluded.author,
            subject = excluded.subject,
            creator = excluded.creator,
            producer = excluded.producer,
            creation_date = excluded.creation_date,
            modification_date = excluded.modification_date,
            scan_date = excluded.scan_date
    """
    
    cursor.execute(query, data)
    conn.commit()
    conn.close()

def get_all_metadata(db_path):
    """Devuelve todos los registros guardados en la base de datos."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM pdf_metadata ORDER BY scan_date DESC")
    rows = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    return rows

def search_metadata(db_path, query_text):
    """Busca registros que coincidan con el término de búsqueda en columnas clave."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    # Búsqueda insensible a mayúsculas/minúsculas usando LIKE
    like_query = f"%{query_text}%"
    cursor.execute("""
        SELECT * FROM pdf_metadata 
        WHERE file_name LIKE ? 
           OR title LIKE ? 
           OR author LIKE ? 
           OR subject LIKE ?
        ORDER BY scan_date DESC
    """, (like_query, like_query, like_query, like_query))
    
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

def delete_metadata_by_path(db_path, file_path):
    """Elimina el registro de un PDF específico mediante su ruta."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM pdf_metadata WHERE file_path = ?", (file_path,))
    conn.commit()
    conn.close()

def clean_non_existent_files(db_path):
    """Elimina de la base de datos los registros de archivos que ya no existen en el disco."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT file_path FROM pdf_metadata")
    rows = cursor.fetchall()
    
    deleted_count = 0
    for row in rows:
        path = row['file_path']
        if not os.path.exists(path):
            cursor.execute("DELETE FROM pdf_metadata WHERE file_path = ?", (path,))
            deleted_count += 1
            
    if deleted_count > 0:
        conn.commit()
        
    conn.close()
    return deleted_count
