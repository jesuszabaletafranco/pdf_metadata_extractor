import os
import re
from datetime import datetime
from pypdf import PdfReader

def parse_pdf_date(date_str):
    """
    Parsea una fecha de metadatos PDF (ej. 'D:20201205142230Z' o 'D:20230512101530-05\'00\'')
    y la devuelve formateada como 'YYYY-MM-DD HH:MM:SS'.
    Si no coincide con el formato esperado, devuelve la cadena original limpia.
    """
    if not date_str or not isinstance(date_str, str):
        return None
    
    # Limpiar espacios y comillas externas si existen
    date_str = date_str.strip()
    
    # Regex para extraer partes de la fecha PDF estándar: D:YYYYMMDDHHmmSSOHH'mm'
    # Ejemplo: D:20210928165011+02'00'
    match = re.match(r"^D:?(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?", date_str)
    
    if match:
        year = match.group(1)
        month = match.group(2) or "01"
        day = match.group(3) or "01"
        hour = match.group(4) or "00"
        minute = match.group(5) or "00"
        second = match.group(6) or "00"
        
        try:
            dt = datetime(int(year), int(month), int(day), int(hour), int(minute), int(second))
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            # En caso de fecha inválida (ej. mes 13), volvemos a la cadena limpia
            pass
            
    # Si no coincide con el patrón D:, quitar el prefijo D: si existe y devolver lo que quede
    if date_str.startswith("D:"):
        return date_str[2:]
        
    return date_str

def extract_pdf_metadata(file_path):
    """
    Abre un archivo PDF y extrae sus metadatos y número de páginas.
    Devuelve un diccionario estructurado listo para SQLite o None si ocurre un error.
    """
    if not os.path.exists(file_path):
        return None
        
    try:
        # Obtener datos del sistema de archivos
        file_name = os.path.basename(file_path)
        file_size_kb = round(os.path.getsize(file_path) / 1024, 2)
        
        # Leer el PDF
        reader = PdfReader(file_path)
        
        # Obtener metadatos
        meta = reader.metadata
        page_count = len(reader.pages)
        
        # Extraer campos de manera segura (algunos archivos pueden tener metadatos corruptos o vacíos)
        title = meta.get('/Title') if meta else None
        author = meta.get('/Author') if meta else None
        subject = meta.get('/Subject') if meta else None
        creator = meta.get('/Creator') if meta else None
        producer = meta.get('/Producer') if meta else None
        creation_date_raw = meta.get('/CreationDate') if meta else None
        mod_date_raw = meta.get('/ModDate') if meta else None
        
        # Convertir metadatos a strings limpios (evitar objetos extraños o bytes)
        def clean_str(val):
            if val is None:
                return ""
            if isinstance(val, bytes):
                try:
                    return val.decode('utf-8', errors='ignore')
                except Exception:
                    return str(val)
            return str(val).strip()

        # Formatear fechas
        creation_date = parse_pdf_date(clean_str(creation_date_raw))
        modification_date = parse_pdf_date(clean_str(mod_date_raw))
        
        # Si las fechas formateadas son nulas, dejamos vacío
        creation_date = creation_date if creation_date else ""
        modification_date = modification_date if modification_date else ""
        
        return {
            "file_path": file_path,
            "file_name": file_name,
            "file_size_kb": file_size_kb,
            "page_count": page_count,
            "title": clean_str(title),
            "author": clean_str(author),
            "subject": clean_str(subject),
            "creator": clean_str(creator),
            "producer": clean_str(producer),
            "creation_date": creation_date,
            "modification_date": modification_date,
            "scan_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
    except Exception as e:
        print(f"Error al extraer metadatos de {file_path}: {e}")
        # Devolver diccionario mínimo con el error en el título para diagnóstico
        return {
            "file_path": file_path,
            "file_name": os.path.basename(file_path),
            "file_size_kb": round(os.path.getsize(file_path) / 1024, 2),
            "page_count": 0,
            "title": f"[ERROR] No se pudo leer el archivo: {str(e)}",
            "author": "",
            "subject": "",
            "creator": "",
            "producer": "",
            "creation_date": "",
            "modification_date": "",
            "scan_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
