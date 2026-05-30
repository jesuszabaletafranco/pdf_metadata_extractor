import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import queue

import db_manager
import pdf_extractor

class PDFExtractorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Auditores Auxiliares para el Cambio - Extractor de Metadatos PDF")
        self.root.geometry("1020x680")
        self.root.minimum_size = (900, 600)
        
        # Configurar ruta de base de datos
        self.script_dir = os.path.dirname(os.path.abspath(__file__))
        self.db_path = os.path.join(self.script_dir, "db/pdf_metadata.db")
        
        # Inicializar base de datos
        db_manager.init_db(self.db_path)
        
        # Estado de la aplicación
        self.selected_folder = ""
        self.scanning = False
        self.cancel_scan = False
        self.found_pdfs = []
        self.db_records = []
        
        # Cola para comunicación entre hilos
        self.gui_queue = queue.Queue()
        
        # Aplicar estilos modernos
        self.setup_styles()
        
        # Crear estructura de la interfaz
        self.create_widgets()
        
        # Cargar registros iniciales de la base de datos
        self.refresh_database_view()
        
        # Programar el chequeo de la cola para actualizaciones de la GUI
        self.root.after(100, self.process_queue)

    def setup_styles(self):
        """Define una paleta de colores moderna y configura los estilos de ttk."""
        self.colors = {
            "primary": "#3B82F6",       # Azul moderno
            "primary_dark": "#1D4ED8",  # Azul oscuro para hover
            "bg_dark": "#0F172A",      # Gris pizarra oscuro (Header)
            "bg_light": "#F8FAFC",     # Fondo claro
            "card_bg": "#FFFFFF",      # Fondo de tarjetas
            "border": "#E2E8F0",       # Bordes gris claro
            "text_main": "#0F172A",    # Texto principal oscuro
            "text_muted": "#64748B",   # Texto secundario/atenuado
            "success": "#10B981",      # Verde esmeralda
            "danger": "#EF4444",       # Rojo
            "warning": "#F59E0B"       # Ámbar
        }
        
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # Configurar colores de fondo de la ventana principal
        self.root.configure(bg=self.colors["bg_light"])
        
        # Configurar fuentes globales
        self.font_family = "Segoe UI"
        
        # Estilo de marcos
        self.style.configure("TFrame", background=self.colors["bg_light"])
        self.style.configure("Card.TFrame", background=self.colors["card_bg"], relief="flat")
        self.style.configure("Header.TFrame", background=self.colors["bg_dark"])
        
        # Estilo de etiquetas
        self.style.configure("TLabel", background=self.colors["bg_light"], foreground=self.colors["text_main"], font=(self.font_family, 10))
        self.style.configure("HeaderTitle.TLabel", background=self.colors["bg_dark"], foreground="#FFFFFF", font=(self.font_family, 16, "bold"))
        self.style.configure("HeaderSubtitle.TLabel", background=self.colors["bg_dark"], foreground="#94A3B8", font=(self.font_family, 9))
        
        self.style.configure("SectionTitle.TLabel", background=self.colors["card_bg"], foreground=self.colors["text_main"], font=(self.font_family, 12, "bold"))
        self.style.configure("Path.TLabel", background=self.colors["card_bg"], foreground=self.colors["text_muted"], font=(self.font_family, 9, "italic"))
        self.style.configure("Status.TLabel", background=self.colors["bg_light"], foreground=self.colors["text_muted"], font=(self.font_family, 9))
        
        # Estilo de botones
        # Botón primario (azul)
        self.style.configure("Primary.TButton", background=self.colors["primary"], foreground="#FFFFFF", font=(self.font_family, 10, "bold"), borderwidth=0, focuscolor="")
        self.style.map("Primary.TButton", background=[("active", self.colors["primary_dark"])])
        
        # Botón secundario (gris/blanco)
        self.style.configure("Secondary.TButton", background="#E2E8F0", foreground=self.colors["text_main"], font=(self.font_family, 10), borderwidth=0, focuscolor="")
        self.style.map("Secondary.TButton", background=[("active", "#CBD5E1")])
        
        # Botón peligro (rojo)
        self.style.configure("Danger.TButton", background=self.colors["danger"], foreground="#FFFFFF", font=(self.font_family, 10), borderwidth=0, focuscolor="")
        self.style.map("Danger.TButton", background=[("active", "#B91C1C")])
        
        # Estilo de Notebook (Pestañas)
        self.style.configure("TNotebook", background=self.colors["bg_light"], borderwidth=0)
        self.style.configure("TNotebook.Tab", background="#E2E8F0", foreground=self.colors["text_muted"], font=(self.font_family, 10), padding=(15, 6))
        self.style.map("TNotebook.Tab", 
            background=[("selected", self.colors["card_bg"])],
            foreground=[("selected", self.colors["primary"])],
            font=[("selected", (self.font_family, 10, "bold"))]
        )
        
        # Estilo de Treeview (Tablas)
        self.style.configure("Treeview", 
            background=self.colors["card_bg"], 
            foreground=self.colors["text_main"],
            fieldbackground=self.colors["card_bg"],
            rowheight=26,
            font=(self.font_family, 9),
            borderwidth=0
        )
        self.style.configure("Treeview.Heading", 
            background="#F1F5F9", 
            foreground=self.colors["text_main"], 
            font=(self.font_family, 9, "bold"),
            relief="flat"
        )
        self.style.map("Treeview", 
            background=[("selected", "#DBEAFE")],
            foreground=[("selected", self.colors["primary_dark"])]
        )
        
        # Estilo de Progressbar
        self.style.configure("Horizontal.TProgressbar", thickness=8, background=self.colors["primary"], troughcolor="#E2E8F0")
        
        # Estilo de Checkbutton
        self.style.configure("TCheckbutton", background=self.colors["card_bg"], font=(self.font_family, 9))

    def create_widgets(self):
        """Construye todos los elementos de la interfaz gráfica."""
        # --- HEADER SUPERIOR ---
        header_frame = ttk.Frame(self.root, style="Header.TFrame", padding=(20, 12))
        header_frame.pack(fill="x", side="top")
        
        lbl_title = ttk.Label(header_frame, text="📄 Extractor de Metadatos PDF", style="HeaderTitle.TLabel")
        lbl_title.pack(anchor="w")
        
        lbl_subtitle = ttk.Label(header_frame, text="Escanea los archivos E14 en PDF, extrae sus propiedades y almacénalas en una base de datos local de forma estructurada.", style="HeaderSubtitle.TLabel")
        lbl_subtitle.pack(anchor="w", pady=(2, 0))
        
        # --- CONTENEDOR PRINCIPAL ---
        main_content = ttk.Frame(self.root, padding=15)
        main_content.pack(fill="both", expand=True)
        
        # --- PESTAÑAS (NOTEBOOK) ---
        self.notebook = ttk.Notebook(main_content)
        self.notebook.pack(fill="both", expand=True)
        
        # Crear pestañas
        self.tab_scan = ttk.Frame(self.notebook)
        self.tab_db = ttk.Frame(self.notebook)
        
        self.notebook.add(self.tab_scan, text="  📁 Escanear Carpeta  ")
        self.notebook.add(self.tab_db, text="  🗄️ Visor de Base de Datos  ")
        
        # Inicializar el contenido de cada pestaña
        self.setup_scan_tab()
        self.setup_db_tab()
        
        # --- BARRA DE ESTADO INFERIOR ---
        self.status_frame = ttk.Frame(main_content, padding=(0, 10, 0, 0))
        self.status_frame.pack(fill="x", side="bottom")
        
        self.lbl_status = ttk.Label(self.status_frame, text="Listo.", style="Status.TLabel")
        self.lbl_status.pack(side="left")
        
        self.lbl_db_path = ttk.Label(self.status_frame, text=f"BD: {os.path.basename(self.db_path)}", style="Status.TLabel", foreground=self.colors["text_muted"])
        self.lbl_db_path.pack(side="right")
        
        # Tooltip para la ruta de la base de datos al pasar el mouse
        self.lbl_db_path.bind("<Enter>", lambda e: self.lbl_status.config(text=f"Ruta BD: {self.db_path}"))
        self.lbl_db_path.bind("<Leave>", lambda e: self.lbl_status.config(text="Listo."))

    def setup_scan_tab(self):
        """Configura la pestaña de escaneo."""
        # Panel superior de controles (Tarjeta blanca)
        controls_card = ttk.Frame(self.tab_scan, style="Card.TFrame", padding=15, relief="solid")
        controls_card.pack(fill="x", pady=(10, 10))
        
        # Fila 1: Selección de carpeta
        folder_row = ttk.Frame(controls_card, style="Card.TFrame")
        folder_row.pack(fill="x")
        
        ttk.Label(folder_row, text="Carpeta seleccionada:", font=(self.font_family, 10, "bold"), background=self.colors["card_bg"]).pack(side="left")
        
        self.lbl_selected_path = ttk.Label(folder_row, text="Ninguna carpeta seleccionada...", style="Path.TLabel")
        self.lbl_selected_path.pack(side="left", padx=10, fill="x", expand=True)
        
        btn_browse = ttk.Button(folder_row, text="Examinar...", style="Secondary.TButton", command=self.browse_folder)
        btn_browse.pack(side="right", ipadx=5)
        
        # Separador horizontal
        sep = ttk.Separator(controls_card, orient="horizontal")
        sep.pack(fill="x", pady=12)
        
        # Fila 2: Configuración y Acción
        action_row = ttk.Frame(controls_card, style="Card.TFrame")
        action_row.pack(fill="x")
        
        # Opciones a la izquierda
        options_frame = ttk.Frame(action_row, style="Card.TFrame")
        options_frame.pack(side="left")
        
        self.var_subfolders = tk.BooleanVar(value=True)
        chk_subfolders = ttk.Checkbutton(options_frame, text="Incluir subcarpetas (recursivo)", variable=self.var_subfolders, style="TCheckbutton")
        chk_subfolders.pack(side="left", padx=(0, 15))
        
        self.var_skip_existing = tk.BooleanVar(value=True)
        chk_skip = ttk.Checkbutton(options_frame, text="Omitir PDFs ya guardados en BD", variable=self.var_skip_existing, style="TCheckbutton")
        chk_skip.pack(side="left")
        
        # Botones de acción a la derecha
        buttons_frame = ttk.Frame(action_row, style="Card.TFrame")
        buttons_frame.pack(side="right")
        
        self.btn_cancel = ttk.Button(buttons_frame, text="Cancelar", style="Danger.TButton", command=self.request_cancel_scan, state="disabled")
        self.btn_cancel.pack(side="right", padx=(10, 0), ipadx=8)
        
        self.btn_scan = ttk.Button(buttons_frame, text="🚀 Iniciar Escaneo", style="Primary.TButton", command=self.start_scan, state="disabled")
        self.btn_scan.pack(side="right", ipadx=10)
        
        # Panel central: Tabla de PDFs encontrados (Tarjeta blanca)
        table_card = ttk.Frame(self.tab_scan, style="Card.TFrame", padding=10)
        table_card.pack(fill="both", expand=True)
        
        ttk.Label(table_card, text="Archivos PDF en la carpeta", style="SectionTitle.TLabel").pack(anchor="w", pady=(0, 8))
        
        # Tabla y Scrollbar
        table_container = ttk.Frame(table_card, style="Card.TFrame")
        table_container.pack(fill="both", expand=True)
        
        self.scan_tree = ttk.Treeview(table_container, columns=("name", "status", "size", "title"), show="headings")
        self.scan_tree.heading("name", text="Nombre del archivo", anchor="w")
        self.scan_tree.heading("status", text="Estado de Procesamiento", anchor="center")
        self.scan_tree.heading("size", text="Tamaño", anchor="e")
        self.scan_tree.heading("title", text="Título (Metadato)", anchor="w")
        
        self.scan_tree.column("name", width=250, minwidth=150, anchor="w")
        self.scan_tree.column("status", width=140, minwidth=100, anchor="center")
        self.scan_tree.column("size", width=80, minwidth=60, anchor="e")
        self.scan_tree.column("title", width=350, minwidth=200, anchor="w")
        
        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=self.scan_tree.yview)
        self.scan_tree.configure(yscrollcommand=scrollbar.set)
        
        self.scan_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Panel de Progreso (oculto por defecto, se muestra al escanear)
        self.progress_frame = ttk.Frame(self.tab_scan, style="Card.TFrame", padding=(5, 5, 5, 0))
        self.progress_frame.pack(fill="x", side="bottom")
        
        self.progress_bar = ttk.Progressbar(self.progress_frame, orient="horizontal", style="Horizontal.TProgressbar", mode="determinate")
        self.progress_bar.pack(fill="x", pady=(0, 2))
        
        self.lbl_progress_text = ttk.Label(self.progress_frame, text="Esperando inicio...", font=(self.font_family, 8), foreground=self.colors["text_muted"], background=self.colors["card_bg"])
        self.lbl_progress_text.pack(anchor="w")
        
        # Ocultar panel de progreso inicialmente
        self.progress_frame.pack_forget()

    def setup_db_tab(self):
        """Configura la pestaña de visor de base de datos."""
        # Panel superior de filtros (Tarjeta blanca)
        filter_card = ttk.Frame(self.tab_db, style="Card.TFrame", padding=12, relief="solid")
        filter_card.pack(fill="x", pady=(10, 10))
        
        filter_row = ttk.Frame(filter_card, style="Card.TFrame")
        filter_row.pack(fill="x")
        
        ttk.Label(filter_row, text="🔍 Buscar:", font=(self.font_family, 10, "bold"), background=self.colors["card_bg"]).pack(side="left", padx=(0, 10))
        
        self.entry_search = ttk.Entry(filter_row, font=(self.font_family, 10), width=40)
        self.entry_search.pack(side="left", padx=(0, 10))
        self.entry_search.bind("<KeyRelease>", self.on_search_key)
        
        btn_search = ttk.Button(filter_row, text="Buscar", style="Primary.TButton", command=self.perform_search)
        btn_search.pack(side="left", padx=(0, 5))
        
        btn_clear_search = ttk.Button(filter_row, text="Limpiar", style="Secondary.TButton", command=self.clear_search)
        btn_clear_search.pack(side="left")
        
        # Botones de base de datos a la derecha
        db_buttons = ttk.Frame(filter_row, style="Card.TFrame")
        db_buttons.pack(side="right")
        
        btn_clean_db = ttk.Button(db_buttons, text="🧹 Limpiar Obsoletos", style="Secondary.TButton", command=self.clean_obsolete_records)
        btn_clean_db.pack(side="left", padx=(0, 10))
        
        btn_delete_rec = ttk.Button(db_buttons, text="❌ Eliminar Seleccionado", style="Danger.TButton", command=self.delete_selected_record)
        btn_delete_rec.pack(side="left")
        
        # Panel central: Tabla de registros de la BD (Tarjeta blanca)
        db_table_card = ttk.Frame(self.tab_db, style="Card.TFrame", padding=10)
        db_table_card.pack(fill="both", expand=True)
        
        title_row = ttk.Frame(db_table_card, style="Card.TFrame")
        title_row.pack(fill="x", pady=(0, 8))
        
        ttk.Label(title_row, text="Registros Almacenados", style="SectionTitle.TLabel").pack(side="left")
        
        self.lbl_record_count = ttk.Label(title_row, text="(0 registros)", font=(self.font_family, 9, "italic"), foreground=self.colors["text_muted"], background=self.colors["card_bg"])
        self.lbl_record_count.pack(side="left", padx=10, anchor="s")
        
        ttk.Label(title_row, text="💡 Haz doble clic en una fila para ver todos los detalles", font=(self.font_family, 8, "italic"), foreground=self.colors["primary"], background=self.colors["card_bg"]).pack(side="right")
        
        # Tabla y Scrollbar
        db_table_container = ttk.Frame(db_table_card, style="Card.TFrame")
        db_table_container.pack(fill="both", expand=True)
        
        # Definimos las columnas del visor
        self.db_tree = ttk.Treeview(db_table_container, columns=("id", "name", "pages", "title", "author", "creation_date"), show="headings")
        self.db_tree.heading("id", text="ID", anchor="center")
        self.db_tree.heading("name", text="Nombre del archivo", anchor="w")
        self.db_tree.heading("pages", text="Págs.", anchor="center")
        self.db_tree.heading("title", text="Título", anchor="w")
        self.db_tree.heading("author", text="Autor", anchor="w")
        self.db_tree.heading("creation_date", text="Fecha de Creación", anchor="center")
        
        self.db_tree.column("id", width=40, minwidth=30, anchor="center")
        self.db_tree.column("name", width=220, minwidth=130, anchor="w")
        self.db_tree.column("pages", width=50, minwidth=40, anchor="center")
        self.db_tree.column("title", width=260, minwidth=150, anchor="w")
        self.db_tree.column("author", width=150, minwidth=100, anchor="w")
        self.db_tree.column("creation_date", width=140, minwidth=110, anchor="center")
        
        db_scrollbar_y = ttk.Scrollbar(db_table_container, orient="vertical", command=self.db_tree.yview)
        self.db_tree.configure(yscrollcommand=db_scrollbar_y.set)
        
        self.db_tree.pack(side="left", fill="both", expand=True)
        db_scrollbar_y.pack(side="right", fill="y")
        
        # Evento de doble clic para ver detalles
        self.db_tree.bind("<Double-1>", self.show_record_details)

    # --- LÓGICA DE EVENTOS ---
    
    def browse_folder(self):
        """Abre un selector de directorios y actualiza la interfaz."""
        folder = filedialog.askdirectory(title="Seleccionar Carpeta con Archivos PDF")
        if folder:
            self.selected_folder = os.path.normpath(folder)
            self.lbl_selected_path.config(text=self.selected_folder, foreground=self.colors["text_main"])
            
            # Buscar PDFs en la carpeta seleccionada
            self.lbl_status.config(text="Buscando archivos PDF...")
            self.root.update_idletasks()
            
            self.find_pdfs_in_selected_folder()
            
            if self.found_pdfs:
                self.btn_scan.config(state="normal")
                self.lbl_status.config(text=f"Encontrados {len(self.found_pdfs)} archivos PDF listos para escaneo.")
            else:
                self.btn_scan.config(state="disabled")
                self.lbl_status.config(text="No se encontraron archivos PDF en la carpeta seleccionada.")
                messagebox.showinfo("Sin PDFs", "La carpeta seleccionada no contiene archivos con extensión .pdf")

    def find_pdfs_in_selected_folder(self):
        """Busca archivos .pdf en el directorio seleccionado basándose en la opción recursiva."""
        self.found_pdfs = []
        self.scan_tree.delete(*self.scan_tree.get_children())
        
        recursive = self.var_subfolders.get()
        
        try:
            if recursive:
                for root_dir, _, files in os.walk(self.selected_folder):
                    for file in files:
                        if file.lower().endswith(".pdf"):
                            full_path = os.path.join(root_dir, file)
                            self.found_pdfs.append(full_path)
            else:
                for file in os.listdir(self.selected_folder):
                    if file.lower().endswith(".pdf"):
                        full_path = os.path.join(self.selected_folder, file)
                        self.found_pdfs.append(full_path)
            
            # Insertar en la tabla de escaneo visual con estado 'Pendiente'
            for idx, path in enumerate(self.found_pdfs):
                file_name = os.path.basename(path)
                file_size_kb = round(os.path.getsize(path) / 1024, 2)
                
                # Insertar registro
                iid = self.scan_tree.insert("", "end", values=(
                    file_name,
                    "⌛ Pendiente",
                    f"{file_size_kb:,} KB",
                    ""
                ))
                # Guardar el iid asociado a la ruta
                # En Tkinter podemos asociar metadatos en un diccionario o usar tags
                self.scan_tree.item(iid, tags=(path,))
                
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo acceder a la carpeta:\n{e}")

    def start_scan(self):
        """Inicia el proceso de escaneo en un hilo de ejecución separado."""
        if not self.found_pdfs or self.scanning:
            return
            
        self.scanning = True
        self.cancel_scan = False
        
        # Modificar estado de botones
        self.btn_scan.config(state="disabled")
        self.btn_cancel.config(state="normal")
        self.notebook.tab(1, state="disabled")  # Desactivar pestaña de BD durante escaneo
        
        # Configurar y mostrar barra de progreso
        self.progress_frame.pack(fill="x", side="bottom")
        self.progress_bar.config(maximum=len(self.found_pdfs), value=0)
        self.lbl_progress_text.config(text=f"Iniciando escaneo... 0 de {len(self.found_pdfs)} procesados.")
        self.lbl_status.config(text="Escaneando archivos PDF...")
        
        # Ejecutar en hilo de fondo para no bloquear la UI
        scan_thread = threading.Thread(target=self.background_scan_worker, daemon=True)
        scan_thread.start()

    def request_cancel_scan(self):
        """Solicita la cancelación del escaneo en curso."""
        if self.scanning:
            self.cancel_scan = True
            self.lbl_status.config(text="Cancelando escaneo...")
            self.btn_cancel.config(state="disabled")

    def background_scan_worker(self):
        """Trabajador que corre en segundo plano procesando los PDFs uno a uno."""
        # Obtener los items del Treeview para actualizarlos por orden
        tree_items = self.scan_tree.get_children()
        skip_existing = self.var_skip_existing.get()
        
        # Conectar temporalmente para chequear existencia si skip_existing es True
        existing_paths = set()
        if skip_existing:
            try:
                records = db_manager.get_all_metadata(self.db_path)
                existing_paths = {r["file_path"] for r in records}
            except Exception:
                pass
        
        successful_scans = 0
        failed_scans = 0
        skipped_scans = 0
        
        for idx, (iid, file_path) in enumerate(zip(tree_items, self.found_pdfs)):
            if self.cancel_scan:
                break
                
            file_name = os.path.basename(file_path)
            
            # Chequear si omitir
            if skip_existing and file_path in existing_paths:
                skipped_scans += 1
                self.gui_queue.put({
                    "action": "update_row",
                    "iid": iid,
                    "status": "⏭️ Omitido (Ya en BD)",
                    "title": "(Conservado registro existente)",
                    "progress_value": idx + 1
                })
                continue
            
            # Cambiar estado en UI a 'Procesando...'
            self.gui_queue.put({
                "action": "update_row",
                "iid": iid,
                "status": "🔄 Procesando...",
                "title": "",
                "progress_value": idx
            })
            
            # Extraer los metadatos reales del PDF
            meta_data = pdf_extractor.extract_pdf_metadata(file_path)
            
            if meta_data:
                # Comprobar si fue una extracción exitosa o parcial con error interno
                is_error = meta_data["title"].startswith("[ERROR]")
                
                try:
                    # Guardar en SQLite
                    db_manager.save_pdf_metadata(self.db_path, meta_data)
                    
                    if is_error:
                        status = "⚠️ Error de Lectura"
                        title = meta_data["title"]
                        failed_scans += 1
                    else:
                        status = "✅ Éxito"
                        title = meta_data["title"] if meta_data["title"] else "(Sin Título)"
                        successful_scans += 1
                except Exception as db_err:
                    status = "❌ Error BD"
                    title = f"Error SQLite: {str(db_err)}"
                    failed_scans += 1
            else:
                status = "❌ Fallido"
                title = "Error de archivo"
                failed_scans += 1
                
            # Actualizar fila y barra de progreso
            self.gui_queue.put({
                "action": "update_row",
                "iid": iid,
                "status": status,
                "title": title,
                "progress_value": idx + 1
            })
            
        # Al finalizar el bucle o al cancelar
        self.gui_queue.put({
            "action": "scan_complete",
            "success_count": successful_scans,
            "failed_count": failed_scans,
            "skipped_count": skipped_scans,
            "cancelled": self.cancel_scan
        })

    def process_queue(self):
        """Revisa la cola de mensajería para aplicar cambios en el hilo de la GUI."""
        try:
            while True:
                msg = self.gui_queue.get_nowait()
                action = msg.get("action")
                
                if action == "update_row":
                    iid = msg["iid"]
                    status = msg["status"]
                    title = msg["title"]
                    progress_val = msg["progress_value"]
                    
                    # Actualizar celdas en el Treeview
                    current_values = list(self.scan_tree.item(iid, "values"))
                    current_values[1] = status
                    if title:
                        current_values[3] = title
                        
                    self.scan_tree.item(iid, values=current_values)
                    
                    # Actualizar barra de progreso
                    self.progress_bar.config(value=progress_val)
                    self.lbl_progress_text.config(text=f"Procesando... {progress_val} de {len(self.found_pdfs)} archivos.")
                    
                    # Hacer scroll automático para hacer visible la fila procesada
                    self.scan_tree.see(iid)
                    
                elif action == "scan_complete":
                    self.scanning = False
                    self.btn_cancel.config(state="disabled")
                    self.btn_scan.config(state="normal")
                    self.notebook.tab(1, state="normal")  # Habilitar visor BD de nuevo
                    
                    success = msg["success_count"]
                    failed = msg["failed_count"]
                    skipped = msg["skipped_count"]
                    cancelled = msg["cancelled"]
                    
                    self.progress_frame.pack_forget()  # Ocultar barra de progreso
                    
                    # Refrescar tabla de base de datos
                    self.refresh_database_view()
                    
                    # Mensaje final
                    if cancelled:
                        self.lbl_status.config(text="Escaneo cancelado por el usuario.")
                        messagebox.showwarning("Escaneo Cancelado", 
                            f"El escaneo fue interrumpido.\n\n"
                            f"- PDFs Importados: {success}\n"
                            f"- Fallidos / Errores: {failed}\n"
                            f"- Omitidos: {skipped}")
                    else:
                        self.lbl_status.config(text="Escaneo finalizado con éxito.")
                        messagebox.showinfo("Escaneo Completado", 
                            f"Proceso finalizado correctamente:\n\n"
                            f"- PDFs Guardados con éxito: {success}\n"
                            f"- Fallidos / Errores: {failed}\n"
                            f"- Omitidos (ya existían): {skipped}\n\n"
                            f"Todos los metadatos se guardaron en la base de datos.")
                            
                self.gui_queue.task_done()
        except queue.Empty:
            pass
        finally:
            # Volver a programar el chequeo
            self.root.after(100, self.process_queue)

    # --- MÉTODOS DEL VISOR DE BASE DE DATOS ---

    def refresh_database_view(self):
        """Carga y muestra todos los registros de la base de datos en la tabla."""
        self.db_tree.delete(*self.db_tree.get_children())
        
        try:
            self.db_records = db_manager.get_all_metadata(self.db_path)
            self.lbl_record_count.config(text=f"({len(self.db_records)} registros cargados)")
            
            for rec in self.db_records:
                # Truncar título largo para que quepa bien en la tabla
                title_disp = rec["title"] if rec["title"] else "(Sin Título)"
                author_disp = rec["author"] if rec["author"] else ""
                
                # Insertar en tabla
                iid = self.db_tree.insert("", "end", values=(
                    rec["id"],
                    rec["file_name"],
                    rec["page_count"] if rec["page_count"] > 0 else "-",
                    title_disp,
                    author_disp,
                    rec["creation_date"] if rec["creation_date"] else "-"
                ))
                # Almacenar ID e información completa en el tag
                self.db_tree.item(iid, tags=(rec["file_path"], rec["id"]))
                
        except Exception as e:
            messagebox.showerror("Error de BD", f"No se pudieron cargar los datos:\n{e}")

    def on_search_key(self, event):
        """Manejador del evento de pulsar teclas en la barra de búsqueda (búsqueda interactiva)."""
        # Si presionan Enter, buscar de inmediato
        if event.keysym == "Return":
            self.perform_search()

    def perform_search(self):
        """Filtra y muestra registros que coincidan con la búsqueda."""
        query_text = self.entry_search.get().strip()
        if not query_text:
            self.refresh_database_view()
            return
            
        self.db_tree.delete(*self.db_tree.get_children())
        
        try:
            results = db_manager.search_metadata(self.db_path, query_text)
            self.lbl_record_count.config(text=f"({len(results)} coincidencias para '{query_text}')")
            
            for rec in results:
                title_disp = rec["title"] if rec["title"] else "(Sin Título)"
                author_disp = rec["author"] if rec["author"] else ""
                
                iid = self.db_tree.insert("", "end", values=(
                    rec["id"],
                    rec["file_name"],
                    rec["page_count"] if rec["page_count"] > 0 else "-",
                    title_disp,
                    author_disp,
                    rec["creation_date"] if rec["creation_date"] else "-"
                ))
                self.db_tree.item(iid, tags=(rec["file_path"], rec["id"]))
                
        except Exception as e:
            messagebox.showerror("Error de Búsqueda", f"Error al filtrar los datos:\n{e}")

    def clear_search(self):
        """Limpia el cuadro de búsqueda y restaura la vista completa."""
        self.entry_search.delete(0, tk.END)
        self.refresh_database_view()

    def delete_selected_record(self):
        """Elimina el registro seleccionado tanto de la tabla visual como de la base de datos."""
        selected_item = self.db_tree.selection()
        if not selected_item:
            messagebox.showwarning("Selección Vacía", "Por favor, selecciona un registro de la tabla para eliminarlo.")
            return
            
        # Obtener los tags que contienen la ruta del archivo y el ID
        tags = self.db_tree.item(selected_item[0], "tags")
        if not tags:
            return
            
        file_path = tags[0]
        file_name = self.db_tree.item(selected_item[0], "values")[1]
        
        confirm = messagebox.askyesno("Confirmar Eliminación", 
            f"¿Estás seguro de que deseas eliminar los metadatos de este archivo de la base de datos?\n\n"
            f"Archivo: {file_name}\n\n"
            f"Nota: El archivo físico en tu disco duro NO se borrará, solo se quitarán sus propiedades de la base de datos.")
            
        if confirm:
            try:
                db_manager.delete_metadata_by_path(self.db_path, file_path)
                self.lbl_status.config(text=f"Metadatos de '{file_name}' eliminados.")
                self.refresh_database_view()
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo eliminar el registro:\n{e}")

    def clean_obsolete_records(self):
        """Busca registros en la base de datos cuyos archivos ya no existen y los elimina."""
        confirm = messagebox.askyesno("Limpiar Registros Obsoletos",
            "Esta operación buscará todos los registros en la base de datos SQLite y eliminará aquellos cuyos archivos PDF correspondientes ya no existan en el disco duro (ej. si fueron movidos o borrados).\n\n"
            "¿Deseas continuar?")
            
        if confirm:
            try:
                deleted_count = db_manager.clean_non_existent_files(self.db_path)
                self.refresh_database_view()
                self.lbl_status.config(text=f"Limpieza completada: se eliminaron {deleted_count} registros huérfanos.")
                messagebox.showinfo("Limpieza Completada", 
                    f"Se completó la verificación.\n\n"
                    f"Registros obsoletos eliminados de la base de datos: {deleted_count}")
            except Exception as e:
                messagebox.showerror("Error", f"Ocurrió un error al limpiar los registros:\n{e}")

    def show_record_details(self, event):
        """Abre una ventana emergente detallada y de alto impacto visual con todos los metadatos del PDF."""
        selected_item = self.db_tree.selection()
        if not selected_item:
            return
            
        tags = self.db_tree.item(selected_item[0], "tags")
        if not tags:
            return
            
        selected_path = tags[0]
        
        # Buscar el registro completo en nuestra lista local cargada de la BD
        rec = None
        for r in self.db_records:
            if r["file_path"] == selected_path:
                rec = r
                break
                
        if not rec:
            return
            
        # Crear ventana secundaria elegante
        details_win = tk.Toplevel(self.root)
        details_win.title(f"Detalles: {rec['file_name']}")
        details_win.geometry("700x660")
        details_win.resizable(True, True)
        details_win.transient(self.root)
        details_win.grab_set()
        details_win.configure(bg=self.colors["bg_light"])
        
        # Cabecera de la ventana de detalles
        det_header = ttk.Frame(details_win, style="Header.TFrame", padding=(20, 15))
        det_header.pack(fill="x", side="top")
        
        ttk.Label(det_header, text="📄 Metadatos Extraídos del PDF", style="HeaderTitle.TLabel").pack(anchor="w")
        ttk.Label(det_header, text=f"Archivo: {rec['file_name']}", style="HeaderSubtitle.TLabel", font=(self.font_family, 10)).pack(anchor="w", pady=(4, 0))
        
        # Contenido principal en un Canvas con Scrollbar para pantallas pequeñas
        container = ttk.Frame(details_win, padding=20)
        container.pack(fill="both", expand=True)
        
        # Crear un Frame con fondo blanco para simular una tarjeta
        card = ttk.Frame(container, style="Card.TFrame", padding=15, relief="solid")
        card.pack(fill="both", expand=True)
        
        # Subtítulo de Información del Archivo
        ttk.Label(card, text="Propiedades del Archivo Físico", style="SectionTitle.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        
        # Campos estructurados
        fields = [
            ("Ruta Completa:", rec["file_path"], True),
            ("Tamaño de Archivo:", f"{rec['file_size_kb']:,} KB", False),
            ("Número de Páginas:", f"{rec['page_count']} páginas" if rec["page_count"] > 0 else "Desconocido", False),
            ("Fecha de Escaneo:", rec["scan_date"], False),
        ]
        
        row_idx = 1
        for label, val, is_long in fields:
            ttk.Label(card, text=label, font=(self.font_family, 9, "bold"), background=self.colors["card_bg"], foreground=self.colors["text_muted"]).grid(row=row_idx, column=0, sticky="w", pady=4, padx=(0, 10))
            
            # Si el valor es muy largo, usamos un cuadro de entrada de solo lectura para poder copiarlo
            if is_long:
                ent = ttk.Entry(card, font=(self.font_family, 9))
                ent.insert(0, val)
                ent.config(state="readonly")
                ent.grid(row=row_idx, column=1, sticky="ew", pady=4)
            else:
                ttk.Label(card, text=val, font=(self.font_family, 9), background=self.colors["card_bg"]).grid(row=row_idx, column=1, sticky="w", pady=4)
            row_idx += 1
            
        # Separador
        sep = ttk.Separator(card, orient="horizontal")
        sep.grid(row=row_idx, column=0, columnspan=2, sticky="ew", pady=15)
        row_idx += 1
        
        # Subtítulo de Metadatos Internos del PDF
        ttk.Label(card, text="Metadatos Internos del PDF", style="SectionTitle.TLabel").grid(row=row_idx, column=0, columnspan=2, sticky="w", pady=(0, 10))
        row_idx += 1
        
        pdf_fields = [
            ("Título:", rec["title"] if rec["title"] else "(No Definido)", True),
            ("Autor:", rec["author"] if rec["author"] else "(No Definido)", True),
            ("Asunto:", rec["subject"] if rec["subject"] else "(No Definido)", True),
            ("Creador:", rec["creator"] if rec["creator"] else "(No Definido)", False),
            ("Productor:", rec["producer"] if rec["producer"] else "(No Definido)", False),
            ("Fecha de Creación:", rec["creation_date"] if rec["creation_date"] else "Desconocida", False),
            ("Fecha de Modificación:", rec["modification_date"] if rec["modification_date"] else "Desconocida", False),
        ]
        
        for label, val, is_copyable in pdf_fields:
            ttk.Label(card, text=label, font=(self.font_family, 9, "bold"), background=self.colors["card_bg"], foreground=self.colors["text_muted"]).grid(row=row_idx, column=0, sticky="w", pady=4, padx=(0, 10))
            
            if is_copyable or len(val) > 40:
                ent = ttk.Entry(card, font=(self.font_family, 9))
                ent.insert(0, val)
                ent.config(state="readonly")
                ent.grid(row=row_idx, column=1, sticky="ew", pady=4)
            else:
                ttk.Label(card, text=val, font=(self.font_family, 9), background=self.colors["card_bg"]).grid(row=row_idx, column=1, sticky="w", pady=4)
            row_idx += 1
            
        # Configurar pesos de columnas para expandir las entradas
        card.columnconfigure(1, weight=1)
        
        # Función interna para abrir el archivo PDF
        def open_pdf():
            file_path = rec["file_path"]
            if os.path.exists(file_path):
                try:
                    os.startfile(file_path)
                except Exception as e:
                    messagebox.showerror("Error", f"No se pudo abrir el archivo PDF:\n{e}", parent=details_win)
            else:
                messagebox.showerror("Archivo No Encontrado", f"El archivo PDF no se encuentra en la ruta especificada:\n{file_path}\n\nEs posible que haya sido movido o eliminado.", parent=details_win)

        # Contenedor para botones de acción al fondo
        buttons_frame = ttk.Frame(details_win)
        buttons_frame.pack(side="bottom", fill="x", pady=15)
        
        buttons_subframe = ttk.Frame(buttons_frame)
        buttons_subframe.pack(anchor="center")
        
        # Botón para abrir el PDF
        btn_open = ttk.Button(buttons_subframe, text="Visualizar PDF", style="Primary.TButton", command=open_pdf)
        btn_open.pack(side="left", padx=10, ipadx=15)
        
        # Botón para cerrar
        btn_close = ttk.Button(buttons_subframe, text="Cerrar Detalles", style="Secondary.TButton", command=details_win.destroy)
        btn_close.pack(side="left", padx=10, ipadx=15)

def main():
    root = tk.Tk()
    app = PDFExtractorApp(root)
    #root.attributes('-fullscreen', True)

    width = root.winfo_screenwidth()
    height = root.winfo_screenheight()
    root.geometry(f"{width}x{height}+0+0")
    
    root.mainloop()

if __name__ == "__main__":
    main()
