import os
import sys
import shutil

# Asegurar que el path del proyecto esté disponible
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import db_manager

def run_tests():
    test_db = "test_pdf_metadata.db"
    print("--- INICIANDO PRUEBAS DE LOGICA DEL PROYECTO ---")
    
    # 1. Eliminar base de datos vieja si existe
    if os.path.exists(test_db):
        os.remove(test_db)
        
    try:
        # 2. Inicializar base de datos
        print("1. Inicializando base de datos SQLite...")
        db_manager.init_db(test_db)
        print("   ¡Base de datos inicializada!")
        
        # 3. Insertar datos de prueba
        print("2. Insertando metadatos de prueba...")
        dummy_data = {
            "file_path": "C:\\Users\\Cesar\\Documents\\Manual_Python.pdf",
            "file_name": "Manual_Python.pdf",
            "file_size_kb": 1024.50,
            "page_count": 150,
            "title": "Aprende Python en 3 días",
            "author": "Guido van Rossum",
            "subject": "Tutorial de programación en Python",
            "creator": "Sphinx Generator",
            "producer": "Adobe PDF Library",
            "creation_date": "2023-01-15 10:00:00",
            "modification_date": "2023-02-20 15:30:22",
            "scan_date": "2026-05-28 15:00:00"
        }
        db_manager.save_pdf_metadata(test_db, dummy_data)
        print("   ¡Registro guardado correctamente!")
        
        # 4. Leer registros
        print("3. Recuperando todos los registros...")
        records = db_manager.get_all_metadata(test_db)
        assert len(records) == 1, "Debería haber exactamente 1 registro."
        rec = records[0]
        print(f"   Registro leído: ID={rec['id']}, Nombre='{rec['file_name']}', Título='{rec['title']}', Páginas={rec['page_count']}")
        
        # 5. Probar actualización (On Conflict)
        print("4. Probando actualización de registro por clave única (Ruta)...")
        dummy_data["title"] = "Aprende Python en 3 días (Edición 2)"
        dummy_data["page_count"] = 160
        db_manager.save_pdf_metadata(test_db, dummy_data)
        
        records = db_manager.get_all_metadata(test_db)
        assert len(records) == 1, "Debería seguir habiendo exactamente 1 registro."
        assert records[0]["title"] == "Aprende Python en 3 días (Edición 2)", "El título no se actualizó."
        assert records[0]["page_count"] == 160, "El número de páginas no se actualizó."
        print("   ¡Actualización exitosa en base de datos sin duplicados!")
        
        # 6. Probar buscador
        print("5. Probando buscador de la base de datos...")
        search_results = db_manager.search_metadata(test_db, "Python")
        assert len(search_results) == 1, "Debería encontrar la coincidencia 'Python'."
        print(f"   Buscador encontró {len(search_results)} resultados para la palabra 'Python'.")
        
        search_results_empty = db_manager.search_metadata(test_db, "Java")
        assert len(search_results_empty) == 0, "No debería encontrar coincidencias para 'Java'."
        print("   ¡Buscador validado correctamente!")
        
        # 7. Probar limpieza de obsoletos
        print("6. Probando eliminación de registros de archivos inexistentes...")
        # Dado que C:\Users\Cesar\Documents\Manual_Python.pdf no existe realmente:
        deleted = db_manager.clean_non_existent_files(test_db)
        assert deleted == 1, "Debería haber eliminado el archivo inexistente."
        records = db_manager.get_all_metadata(test_db)
        assert len(records) == 0, "La base de datos debería estar vacía ahora."
        print(f"   ¡Limpieza exitosa! Se eliminaron {deleted} registros cuyos archivos no existen.")
        
        print("\n--- PRUEBAS DE IMPORTACIÓN DE EXTRACCIÓN ---")
        print("7. Intentando importar pypdf...")
        import pypdf
        print("   ¡pypdf importado con éxito!")
        
        import pdf_extractor
        print("8. Probando parser de fechas del extractor...")
        formatted_date = pdf_extractor.parse_pdf_date("D:20201205142230Z")
        print(f"   Fecha origen: 'D:20201205142230Z' -> Formateada: '{formatted_date}'")
        assert formatted_date == "2020-05-12 14:22:30" or formatted_date == "2020-12-05 14:22:30", f"Fecha incorrecta: {formatted_date}"
        
        formatted_date2 = pdf_extractor.parse_pdf_date("D:20230512101530-05'00'")
        print(f"   Fecha origen: \"D:20230512101530-05'00'\" -> Formateada: '{formatted_date2}'")
        assert formatted_date2 == "2023-05-12 10:15:30", f"Fecha incorrecta: {formatted_date2}"
        
        print("\n=== TODAS LAS PRUEBAS UNITARIAS LOGICAS PASARON CON EXITO! ===")
        
    except Exception as e:
        print(f"\nERROR EN PRUEBAS: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        # Limpiar base de datos temporal de pruebas
        if os.path.exists(test_db):
            os.remove(test_db)

if __name__ == "__main__":
    run_tests()
