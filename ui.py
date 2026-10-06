import os
import sys
import json
import subprocess
from pathlib import Path

from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt5.QtGui import QFont, QIcon, QPixmap, QDragEnterEvent, QDropEvent
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QStackedWidget, QLabel, QPushButton, QFileDialog, QFrame, 
    QLineEdit, QComboBox, QFormLayout, QProgressBar, QTextEdit, 
    QRadioButton, QButtonGroup, QGraphicsDropShadowEffect, QMessageBox,
    QListWidget, QListWidgetItem, QAbstractItemView, QSplitter, QScrollArea
)

from detector import get_distro_info, get_de_info
from installer_engine import applications_folder_name

QSS_STYLE = """
/* Main Window */
QMainWindow {
    background-color: #121214;
}

/* Sidebar */
QFrame#Sidebar {
    background-color: #18181c;
    border-right: 1px solid #282830;
}

QLabel#SidebarTitle {
    color: #ffffff;
    font-size: 18px;
    font-weight: bold;
    padding: 20px 10px;
}

QLabel#SidebarStep {
    color: #707080;
    font-size: 13px;
    padding: 12px 20px;
    font-weight: 600;
}

QLabel#SidebarStep[active="true"] {
    color: #6366f1;
    font-weight: bold;
    border-left: 3px solid #6366f1;
    background-color: #1f1f2e;
}

QLabel#SidebarStep[completed="true"] {
    color: #10b981;
}

/* Content Area */
QWidget#ContentArea {
    background-color: #121214;
}

/* Cards */
QFrame#ContentCard {
    background-color: #18181c;
    border: 1px solid #27272a;
    border-radius: 12px;
}

/* Drag and Drop Area */
QFrame#DragDropArea {
    border: 2px dashed #3f3f46;
    border-radius: 12px;
    background-color: #18181c;
}

QFrame#DragDropArea[drag_active="true"] {
    border: 2px dashed #6366f1;
    background-color: #1e1b4b;
}

QLabel#DragDropLabel {
    color: #f4f4f5;
    font-size: 16px;
    font-weight: bold;
}

QLabel#DragDropSublabel {
    color: #71717a;
    font-size: 12px;
}

/* Typography */
QLabel#StepTitle {
    color: #ffffff;
    font-size: 20px;
    font-weight: bold;
}

QLabel#StepDescription {
    color: #a1a1aa;
    font-size: 13px;
}

QLabel#FormLabel {
    color: #e4e4e7;
    font-size: 13px;
    font-weight: 500;
}

/* General Buttons */
QPushButton {
    background-color: #27272a;
    color: #e4e4e7;
    border: 1px solid #3f3f46;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton:hover {
    background-color: #3f3f46;
    border-color: #52525b;
}

QPushButton:pressed {
    background-color: #18181c;
}

QPushButton#PrimaryButton {
    background-color: #6366f1;
    color: #ffffff;
    border: none;
}

QPushButton#PrimaryButton:hover {
    background-color: #4f46e5;
}

QPushButton#PrimaryButton:disabled {
    background-color: #1f1f23;
    color: #52525b;
}

/* Inputs */
QLineEdit, QComboBox {
    background-color: #1f1f23;
    color: #f4f4f5;
    border: 1px solid #27272a;
    border-radius: 6px;
    padding: 8px 12px;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid #6366f1;
}

/* Progress Bar */
QProgressBar {
    border: 1px solid #27272a;
    border-radius: 6px;
    text-align: center;
    background-color: #18181c;
    color: #ffffff;
    font-weight: bold;
}

QProgressBar::chunk {
    background-color: #6366f1;
    border-radius: 5px;
}

/* Log Terminal */
QTextEdit#TerminalLog {
    background-color: #09090b;
    color: #34d399;
    font-family: 'Courier New', Courier, monospace;
    font-size: 12px;
    border: 1px solid #27272a;
    border-radius: 8px;
    padding: 10px;
}

/* Info Badges */
QFrame#SystemBadge {
    background-color: #27272a;
    border-radius: 6px;
    padding: 6px 12px;
}

QLabel#BadgeLabel {
    color: #a1a1aa;
    font-size: 11px;
}

QLabel#BadgeValue {
    color: #ffffff;
    font-size: 13px;
    font-weight: bold;
}

/* Navigation Tab Bar */
QFrame#NavBar {
    background-color: #18181c;
    border-bottom: 1px solid #282830;
    min-height: 50px;
    max-height: 50px;
}

QPushButton#NavTabButton {
    background-color: transparent;
    color: #a1a1aa;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0px;
    padding: 12px 25px;
    font-size: 14px;
    font-weight: bold;
}

QPushButton#NavTabButton:hover {
    color: #ffffff;
    background-color: #27272a;
}

QPushButton#NavTabButton[active="true"] {
    color: #6366f1;
    border-bottom: 2px solid #6366f1;
}

/* Icon Repair Box styling */
QFrame#RepairBox {
    background-color: #1f1f23;
    border: 1px dashed #3f3f46;
    border-radius: 8px;
    padding: 12px;
    margin-top: 10px;
}

QLabel#IconErrorText {
    color: #ef4444;
    font-weight: bold;
    font-size: 12px;
}

QPushButton#DestructiveButton {
    background-color: #1a0f0f;
    color: #ef4444;
    border: 1px solid #ef4444;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton#DestructiveButton:hover {
    background-color: #ef4444;
    color: #ffffff;
    border-color: #ef4444;
}

QPushButton#DestructiveButton:pressed {
    background-color: #b91c1c;
    color: #ffffff;
}

QPushButton#DestructiveButton:disabled {
    background-color: #1f1f23;
    color: #52525b;
    border-color: #27272a;
}

/* Script Sequence Builder */
QFrame#SeqBuilderFrame {
    background-color: #18181c;
    border: 1px solid #27272a;
    border-radius: 10px;
    padding: 8px;
}

QLabel#SeqPanelTitle {
    color: #a1a1aa;
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 1px;
    padding: 4px 0px;
}

QListWidget#ScriptList {
    background-color: #09090b;
    color: #d4d4d8;
    border: 1px solid #3f3f46;
    border-radius: 6px;
    font-size: 12px;
    font-family: 'Courier New', monospace;
    padding: 4px;
    selection-background-color: #4f46e5;
    selection-color: #ffffff;
}

QListWidget#ScriptList::item {
    padding: 5px 8px;
    border-radius: 4px;
    margin: 1px 0px;
}

QListWidget#ScriptList::item:hover {
    background-color: #27272a;
}

QListWidget#ScriptList::item:selected {
    background-color: #4f46e5;
    color: #ffffff;
}

QPushButton#SeqCtrlButton {
    background-color: #27272a;
    color: #e4e4e7;
    border: 1px solid #3f3f46;
    border-radius: 5px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: bold;
    min-width: 60px;
}

QPushButton#SeqCtrlButton:hover {
    background-color: #3f3f46;
}

QPushButton#SeqCtrlButton:disabled {
    color: #52525b;
    border-color: #27272a;
}

QPushButton#SeqAddButton {
    background-color: #14532d;
    color: #86efac;
    border: 1px solid #16a34a;
    border-radius: 5px;
    padding: 5px 12px;
    font-size: 13px;
    font-weight: bold;
}

QPushButton#SeqAddButton:hover {
    background-color: #166534;
    color: #ffffff;
}

QPushButton#SeqAddButton:disabled {
    background-color: #1f1f23;
    color: #52525b;
    border-color: #27272a;
}

QPushButton#SeqRemoveButton {
    background-color: #450a0a;
    color: #fca5a5;
    border: 1px solid #991b1b;
    border-radius: 5px;
    padding: 5px 12px;
    font-size: 13px;
    font-weight: bold;
}

QPushButton#SeqRemoveButton:hover {
    background-color: #7f1d1d;
    color: #ffffff;
}

QPushButton#SeqRemoveButton:disabled {
    background-color: #1f1f23;
    color: #52525b;
    border-color: #27272a;
}
"""

class DragDropArea(QFrame):
    fileDropped = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("DragDropArea")
        self.setAcceptDrops(True)
        self.setProperty("drag_active", False)
        
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        
        self.icon_label = QLabel(self)
        self.icon_label.setText("📦")
        self.icon_label.setStyleSheet("font-size: 48px; margin-bottom: 10px;")
        self.icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.icon_label)
        
        self.label = QLabel("Arraste e solte o arquivo .tar.* aqui", self)
        self.label.setObjectName("DragDropLabel")
        self.label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label)
        
        self.sublabel = QLabel("Ou clique no botão abaixo para buscar no computador", self)
        self.sublabel.setObjectName("DragDropSublabel")
        self.sublabel.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.sublabel)
        
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and any(urls[0].toLocalFile().lower().endswith(ext) for ext in ['.tar', '.gz', '.xz', '.bz2', '.tgz']):
                event.acceptProposedAction()
                self.setProperty("drag_active", True)
                self.style().polish(self)
                
    def dragLeaveEvent(self, event):
        self.setProperty("drag_active", False)
        self.style().polish(self)
        
    def dropEvent(self, event: QDropEvent):
        self.setProperty("drag_active", False)
        self.style().polish(self)
        if event.mimeData().hasUrls():
            file_path = event.mimeData().urls()[0].toLocalFile()
            self.fileDropped.emit(file_path)

class InstallWorker(QThread):
    progress = pyqtSignal(int)
    log = pyqtSignal(str)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, tar_path, install_args):
        super().__init__()
        self.tar_path = tar_path
        self.install_args = install_args
        self.process = None
        
    def run(self):
        engine_dir = os.path.dirname(os.path.abspath(__file__))
        engine_script = os.path.join(engine_dir, 'installer_engine.py')
        
        cmd = []
        if self.install_args['type'] == 'system':
            cmd += ['pkexec']
            
        cmd += ['python3', engine_script, self.tar_path]
        
        if self.install_args['mode'] == 'binary':
            cmd += [
                '--action', 'install-binary',
                '--name', self.install_args['name'],
                '--id', self.install_args['id'],
                '--exec', self.install_args['exec'],
                '--type', self.install_args['type']
            ]
            if self.install_args.get('icon'):
                cmd += ['--icon', self.install_args['icon']]
            if self.install_args.get('category'):
                cmd += ['--category', self.install_args['category']]
            if self.install_args.get('wm_class'):
                cmd += ['--wm-class', self.install_args['wm_class']]
        elif self.install_args['mode'] == 'script':
            cmd += [
                '--action', 'install-script',
                '--name', self.install_args['name'],
                '--id', self.install_args['id'],
                '--script-cmds', self.install_args['script_cmds'],  # JSON array
                '--exec', self.install_args['exec'],
                '--type', self.install_args['type']
            ]
            if self.install_args['icon']:
                cmd += ['--icon', self.install_args['icon']]
        else:
            cmd += [
                '--action', 'install-source',
                '--name', self.install_args['name'],
                '--id', self.install_args['id'],
                '--build-cmds', self.install_args['build_cmds'],
                '--type', self.install_args['type']
            ]

        self.log.emit(f"Comando executado: {' '.join(cmd)}")
        
        try:
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            while True:
                line = self.process.stdout.readline()
                if not line and self.process.poll() is not None:
                    break
                if line:
                    clean_line = line.strip()
                    if clean_line.startswith("PROGRESS:"):
                        try:
                            val = int(clean_line.split(":")[1])
                            self.progress.emit(val)
                        except ValueError:
                            pass
                    elif clean_line.startswith("LOG:"):
                        self.log.emit(clean_line.split(":", 1)[1])
                    else:
                        self.log.emit(clean_line)
                        
            rc = self.process.poll()
            if rc == 0:
                self.finished.emit(True, "")
            else:
                self.finished.emit(False, f"O processo terminou com código de saída {rc}")
        except Exception as e:
            self.finished.emit(False, str(e))

class InstarllerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Instarller")
        self.resize(880, 600)
        self.setMinimumSize(820, 520)
        
        self.tar_path = None
        self.analysis_result = None
        self.worker = None
        self.installed_apps = []
        
        # System info cache
        self.distro = get_distro_info()
        self.de = get_de_info()
        
        self.init_ui()
        self.setStyleSheet(QSS_STYLE)
        
    def init_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 1. Sidebar Frame (Left)
        self.sidebar = QFrame(self)
        self.sidebar.setObjectName("Sidebar")
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)
        
        logo_label = QLabel("📥 Instarller", self.sidebar)
        logo_label.setObjectName("SidebarTitle")
        logo_label.setAlignment(Qt.AlignCenter)
        sidebar_layout.addWidget(logo_label)
        
        # Steps indicator for install mode
        self.step_labels = []
        steps = [
            "1. Selecionar Arquivo",
            "2. Configurar",
            "3. Instalar",
            "4. Concluído"
        ]
        for step in steps:
            lbl = QLabel(step, self.sidebar)
            lbl.setObjectName("SidebarStep")
            lbl.setProperty("active", False)
            lbl.setProperty("completed", False)
            sidebar_layout.addWidget(lbl)
            self.step_labels.append(lbl)
            
        # Manage mode sidebar label
        self.lbl_sidebar_manage = QLabel("⚙️ Gerenciar Apps", self.sidebar)
        self.lbl_sidebar_manage.setObjectName("SidebarStep")
        self.lbl_sidebar_manage.setStyleSheet("color: #6366f1; font-weight: bold; border-left: 3px solid #6366f1; background-color: #1f1f2e;")
        self.lbl_sidebar_manage.setVisible(False)
        sidebar_layout.addWidget(self.lbl_sidebar_manage)
        
        sidebar_layout.addStretch()
        
        # Badges at bottom of sidebar
        sys_layout = QVBoxLayout()
        sys_layout.setContentsMargins(15, 15, 15, 15)
        sys_layout.setSpacing(10)
        
        distro_badge = QFrame(self.sidebar)
        distro_badge.setObjectName("SystemBadge")
        db_layout = QVBoxLayout(distro_badge)
        db_layout.setContentsMargins(8, 8, 8, 8)
        db_layout.setSpacing(2)
        dbl = QLabel("DISTRO DETECTADA", distro_badge)
        dbl.setObjectName("BadgeLabel")
        dbv = QLabel(self.distro['name'], distro_badge)
        dbv.setObjectName("BadgeValue")
        db_layout.addWidget(dbl)
        db_layout.addWidget(dbv)
        sys_layout.addWidget(distro_badge)
        
        de_badge = QFrame(self.sidebar)
        de_badge.setObjectName("SystemBadge")
        deb_layout = QVBoxLayout(de_badge)
        deb_layout.setContentsMargins(8, 8, 8, 8)
        deb_layout.setSpacing(2)
        debl = QLabel("AMBIENTE GRÁFICO", de_badge)
        debl.setObjectName("BadgeLabel")
        debv = QLabel(self.de['name'], de_badge)
        debv.setObjectName("BadgeValue")
        deb_layout.addWidget(debl)
        deb_layout.addWidget(debv)
        sys_layout.addWidget(de_badge)
        
        sidebar_layout.addLayout(sys_layout)
        main_layout.addWidget(self.sidebar, 1)
        
        # 2. Right Side Layout (Navbar + Stacked Widget)
        right_panel = QWidget(central_widget)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        
        # Top Navigation Bar
        self.navbar = QFrame(right_panel)
        self.navbar.setObjectName("NavBar")
        nav_layout = QHBoxLayout(self.navbar)
        nav_layout.setContentsMargins(15, 0, 15, 0)
        nav_layout.setSpacing(10)
        
        self.btn_nav_install = QPushButton("Instalar Novo", self.navbar)
        self.btn_nav_install.setObjectName("NavTabButton")
        self.btn_nav_install.setProperty("active", True)
        self.btn_nav_install.clicked.connect(self.show_install_tab)
        
        self.btn_nav_manage = QPushButton("Gerenciar Programas", self.navbar)
        self.btn_nav_manage.setObjectName("NavTabButton")
        self.btn_nav_manage.setProperty("active", False)
        self.btn_nav_manage.clicked.connect(self.show_manage_tab)
        
        nav_layout.addWidget(self.btn_nav_install)
        nav_layout.addWidget(self.btn_nav_manage)
        nav_layout.addStretch()
        
        right_layout.addWidget(self.navbar)
        
        # Content Stack containing Install Wizard and App Manager
        self.main_stack = QStackedWidget(right_panel)
        self.main_stack.setObjectName("ContentArea")
        
        # Install Wizard Sub-Stack
        self.stack = QStackedWidget(self.main_stack)
        self.stack.setObjectName("ContentArea")
        self.create_step1_selection()
        self.create_step2_configuration()
        self.create_step3_installation()
        self.create_step4_success()
        self.main_stack.addWidget(self.stack)
        
        # App Manager View
        self.create_manage_page()
        self.main_stack.addWidget(self.manage_page)
        
        right_layout.addWidget(self.main_stack)
        main_layout.addWidget(right_panel, 3)
        
        self.set_active_step(0)
        
    def set_active_step(self, index):
        self.stack.setCurrentIndex(index)
        for i, lbl in enumerate(self.step_labels):
            lbl.setProperty("active", i == index)
            lbl.setProperty("completed", i < index)
            lbl.style().polish(lbl)
            
    def show_install_tab(self):
        self.main_stack.setCurrentIndex(0)
        self.btn_nav_install.setProperty("active", True)
        self.btn_nav_manage.setProperty("active", False)
        self.btn_nav_install.style().polish(self.btn_nav_install)
        self.btn_nav_manage.style().polish(self.btn_nav_manage)
        
        for lbl in self.step_labels:
            lbl.setVisible(True)
        self.lbl_sidebar_manage.setVisible(False)
        
    def show_manage_tab(self):
        self.main_stack.setCurrentIndex(1)
        self.btn_nav_install.setProperty("active", False)
        self.btn_nav_manage.setProperty("active", True)
        self.btn_nav_install.style().polish(self.btn_nav_install)
        self.btn_nav_manage.style().polish(self.btn_nav_manage)
        
        for lbl in self.step_labels:
            lbl.setVisible(False)
        self.lbl_sidebar_manage.setVisible(True)
        
        self.refresh_installed_apps()
        
    # --- STEP 1: SELECTION ---
    def create_step1_selection(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        title = QLabel("Instalar aplicativo compactado", page)
        title.setObjectName("StepTitle")
        layout.addWidget(title)
        
        desc = QLabel("Selecione um pacote compactado (.tar, .tar.gz, .tar.xz, .tar.bz2) para instalar no seu sistema com integração automática de atalhos e menus.", page)
        desc.setObjectName("StepDescription")
        desc.setWordWrap(True)
        layout.addWidget(desc)
        
        self.drag_drop_area = DragDropArea(page)
        self.drag_drop_area.fileDropped.connect(self.on_file_selected)
        layout.addWidget(self.drag_drop_area, 1)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_select_file = QPushButton("Procurar Arquivo...", page)
        self.btn_select_file.setObjectName("PrimaryButton")
        self.btn_select_file.clicked.connect(self.browse_file)
        btn_layout.addWidget(self.btn_select_file)
        
        layout.addLayout(btn_layout)
        self.stack.addWidget(page)
        
    def browse_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, 
            "Selecionar pacote compactado", 
            "", 
            "Arquivos compactados (*.tar *.tar.gz *.tar.xz *.tar.bz2 *.tgz)"
        )
        if path:
            self.on_file_selected(path)
            
    def on_file_selected(self, path):
        self.tar_path = path
        self.log_terminal.clear()
        
        self.btn_select_file.setEnabled(False)
        self.btn_select_file.setText("Analisando...")
        QApplication.processEvents()
        
        from installer_engine import InstallerEngine
        engine = InstallerEngine()
        analysis = engine.analyze_tarball(path)
        
        self.btn_select_file.setEnabled(True)
        self.btn_select_file.setText("Procurar Arquivo...")
        
        if not analysis['is_valid'] or analysis['error']:
            QMessageBox.critical(self, "Erro de Leitura", f"Não foi possível abrir o arquivo:\n{analysis['error']}")
            return
            
        self.analysis_result = analysis
        self.populate_config_form()
        self.set_active_step(1)
        
    # --- STEP 2: CONFIGURATION ---
    def create_step2_configuration(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 20, 30, 20)
        layout.setSpacing(12)

        title = QLabel("Configurar Aplicativo", page)
        title.setObjectName("StepTitle")
        layout.addWidget(title)

        desc = QLabel("Ajuste os parâmetros de instalação e atalhos de menu.", page)
        desc.setObjectName("StepDescription")
        layout.addWidget(desc)

        card = QFrame(page)
        card.setObjectName("ContentCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 15, 20, 15)
        card_layout.setSpacing(12)

        # Knowledge Base Ecosystem Badge
        self.lbl_ecosystem_badge = QLabel(card)
        self.lbl_ecosystem_badge.setStyleSheet("""
            QLabel {
                background-color: rgba(30, 144, 255, 0.15);
                color: #64b5f6;
                border: 1px solid #1e88e5;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 13px;
                font-weight: bold;
            }
        """)
        self.lbl_ecosystem_badge.setVisible(False)
        card_layout.addWidget(self.lbl_ecosystem_badge)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignLeft)

        self.input_name = QLineEdit(card)
        self.input_name.textChanged.connect(self.auto_fill_id)
        lbl_name = QLabel("Nome de Exibição:", card)
        lbl_name.setObjectName("FormLabel")
        form.addRow(lbl_name, self.input_name)

        self.input_id = QLineEdit(card)
        lbl_id = QLabel("ID do Aplicativo (slug):", card)
        lbl_id.setObjectName("FormLabel")
        form.addRow(lbl_id, self.input_id)

        self.dest_group = QButtonGroup(card)
        dest_layout = QHBoxLayout()
        self.radio_user = QRadioButton("Apenas para meu usuário (~/.local)", card)
        self.radio_user.setChecked(True)
        self.radio_system = QRadioButton("Para todo o sistema (/opt) - requer root", card)
        self.dest_group.addButton(self.radio_user)
        self.dest_group.addButton(self.radio_system)
        dest_layout.addWidget(self.radio_user)
        dest_layout.addWidget(self.radio_system)
        lbl_dest = QLabel("Local de Instalação:", card)
        lbl_dest.setObjectName("FormLabel")
        form.addRow(lbl_dest, dest_layout)

        # Modo de instalação selecionável
        self.combo_mode = QComboBox(card)
        self.combo_mode.addItem("📦 Binário Pré-compilado", "binary")
        self.combo_mode.addItem("📜 Executar Script Instalador (.sh)", "script")
        self.combo_mode.addItem("⚙️ Compilar Código Fonte (Makefile / CMake)", "source")
        self.combo_mode.currentIndexChanged.connect(self._on_mode_changed)
        lbl_mode = QLabel("Modo de Instalação:", card)
        lbl_mode.setObjectName("FormLabel")
        form.addRow(lbl_mode, self.combo_mode)

        self.combo_exec = QComboBox(card)
        self.lbl_exec = QLabel("Executável Principal:", card)
        self.lbl_exec.setObjectName("FormLabel")
        form.addRow(self.lbl_exec, self.combo_exec)

        self.combo_icon = QComboBox(card)
        self.lbl_icon = QLabel("Ícone do Menu:", card)
        self.lbl_icon.setObjectName("FormLabel")
        form.addRow(self.lbl_icon, self.combo_icon)

        self.combo_category = QComboBox(card)
        self.combo_category.addItems(["Utility", "Development", "Office", "Graphics", "Game", "Network", "AudioVideo"])
        lbl_cat = QLabel("Categoria do Menu:", card)
        lbl_cat.setObjectName("FormLabel")
        form.addRow(lbl_cat, self.combo_category)

        # Build / source commands (shown only for source type)
        self.lbl_build = QLabel("Comandos de Compilação:", card)
        self.lbl_build.setObjectName("FormLabel")
        self.input_build = QLineEdit(card)
        self.input_build.setPlaceholderText("./configure, make, make install")
        self.input_build.setText("./configure, make, make install")
        form.addRow(self.lbl_build, self.input_build)

        card_layout.addLayout(form)

        self.lbl_cli_info = QLabel(card)
        self.lbl_cli_info.setStyleSheet("color: #81c784; font-size: 12px; padding: 4px;")
        self.lbl_cli_info.setVisible(False)
        card_layout.addWidget(self.lbl_cli_info)

        layout.addWidget(card)

        # ── Script Sequence Builder (shown only for 'script' packages) ──────────
        self.seq_builder_container = QFrame(page)
        self.seq_builder_container.setObjectName("SeqBuilderFrame")
        seq_outer = QVBoxLayout(self.seq_builder_container)
        seq_outer.setContentsMargins(12, 10, 12, 10)
        seq_outer.setSpacing(8)

        seq_header = QLabel("🔢  SEQUÊNCIA DE INSTALAÇÃO", self.seq_builder_container)
        seq_header.setObjectName("SeqPanelTitle")
        seq_outer.addWidget(seq_header)

        seq_hint = QLabel(
            "Arraste ou use os botões ▲▼ para reordenar. "
            "Dê duplo clique num script detectado para adicioná-lo, ou "
            "escreva um comando personalizado no campo abaixo.",
            self.seq_builder_container
        )
        seq_hint.setObjectName("StepDescription")
        seq_hint.setWordWrap(True)
        seq_outer.addWidget(seq_hint)

        columns = QHBoxLayout()
        columns.setSpacing(10)

        # Left column – detected scripts
        left_col = QVBoxLayout()
        lbl_detected = QLabel("SCRIPTS DETECTADOS", self.seq_builder_container)
        lbl_detected.setObjectName("SeqPanelTitle")
        left_col.addWidget(lbl_detected)

        self.list_detected_scripts = QListWidget(self.seq_builder_container)
        self.list_detected_scripts.setObjectName("ScriptList")
        self.list_detected_scripts.setDragEnabled(False)
        self.list_detected_scripts.setSelectionMode(QAbstractItemView.SingleSelection)
        self.list_detected_scripts.itemDoubleClicked.connect(self._seq_add_selected_detected)
        left_col.addWidget(self.list_detected_scripts)

        btn_add_detected = QPushButton("➕ Adicionar", self.seq_builder_container)
        btn_add_detected.setObjectName("SeqAddButton")
        btn_add_detected.clicked.connect(self._seq_add_selected_detected)
        left_col.addWidget(btn_add_detected)

        columns.addLayout(left_col, 1)

        # Center – arrow spacer
        arrow_lbl = QLabel("→", self.seq_builder_container)
        arrow_lbl.setStyleSheet("color: #6366f1; font-size: 22px; font-weight: bold;")
        arrow_lbl.setAlignment(Qt.AlignCenter)
        columns.addWidget(arrow_lbl)

        # Right column – sequence
        right_col = QVBoxLayout()
        lbl_sequence = QLabel("SEQUÊNCIA (em ordem de execução)", self.seq_builder_container)
        lbl_sequence.setObjectName("SeqPanelTitle")
        right_col.addWidget(lbl_sequence)

        self.list_sequence = QListWidget(self.seq_builder_container)
        self.list_sequence.setObjectName("ScriptList")
        self.list_sequence.setDragDropMode(QAbstractItemView.InternalMove)
        self.list_sequence.setDefaultDropAction(Qt.MoveAction)
        self.list_sequence.setSelectionMode(QAbstractItemView.SingleSelection)
        right_col.addWidget(self.list_sequence)

        # Sequence controls
        seq_ctrl_row = QHBoxLayout()
        seq_ctrl_row.setSpacing(6)

        self.btn_seq_up = QPushButton("▲ Subir", self.seq_builder_container)
        self.btn_seq_up.setObjectName("SeqCtrlButton")
        self.btn_seq_up.clicked.connect(self._seq_move_up)

        self.btn_seq_down = QPushButton("▼ Descer", self.seq_builder_container)
        self.btn_seq_down.setObjectName("SeqCtrlButton")
        self.btn_seq_down.clicked.connect(self._seq_move_down)

        self.btn_seq_remove = QPushButton("✕ Remover", self.seq_builder_container)
        self.btn_seq_remove.setObjectName("SeqRemoveButton")
        self.btn_seq_remove.clicked.connect(self._seq_remove_selected)

        seq_ctrl_row.addWidget(self.btn_seq_up)
        seq_ctrl_row.addWidget(self.btn_seq_down)
        seq_ctrl_row.addStretch()
        seq_ctrl_row.addWidget(self.btn_seq_remove)
        right_col.addLayout(seq_ctrl_row)

        columns.addLayout(right_col, 2)
        seq_outer.addLayout(columns)

        # Custom command field
        custom_row = QHBoxLayout()
        custom_row.setSpacing(8)
        self.input_custom_cmd = QLineEdit(self.seq_builder_container)
        self.input_custom_cmd.setPlaceholderText("Comando personalizado, ex: ./pre_install.sh --silent")
        self.btn_add_custom = QPushButton("+ Adicionar Personalizado", self.seq_builder_container)
        self.btn_add_custom.setObjectName("SeqAddButton")
        self.btn_add_custom.clicked.connect(self._seq_add_custom_cmd)
        custom_row.addWidget(self.input_custom_cmd, 1)
        custom_row.addWidget(self.btn_add_custom)
        seq_outer.addLayout(custom_row)

        layout.addWidget(self.seq_builder_container, 1)
        self.seq_builder_container.setVisible(False)
        # ── end sequence builder ─────────────────────────────────────────────────

        btn_layout = QHBoxLayout()
        self.btn_back_to_selection = QPushButton("Voltar", page)
        self.btn_back_to_selection.clicked.connect(lambda: self.set_active_step(0))

        self.btn_start_install = QPushButton("Instalar", page)
        self.btn_start_install.setObjectName("PrimaryButton")
        self.btn_start_install.clicked.connect(self.start_installation)

        btn_layout.addWidget(self.btn_back_to_selection)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_start_install)

        layout.addLayout(btn_layout)
        self.stack.addWidget(page)

    # ── Sequence builder helpers ─────────────────────────────────────────────
    def _seq_add_selected_detected(self, *_):
        item = self.list_detected_scripts.currentItem()
        if item:
            script_path = item.data(Qt.UserRole)
            cmd = f"./{script_path}" if not script_path.startswith('./') else script_path
            self.list_sequence.addItem(cmd)

    def _seq_add_custom_cmd(self):
        cmd = self.input_custom_cmd.text().strip()
        if cmd:
            self.list_sequence.addItem(cmd)
            self.input_custom_cmd.clear()

    def _seq_move_up(self):
        row = self.list_sequence.currentRow()
        if row > 0:
            item = self.list_sequence.takeItem(row)
            self.list_sequence.insertItem(row - 1, item)
            self.list_sequence.setCurrentRow(row - 1)

    def _seq_move_down(self):
        row = self.list_sequence.currentRow()
        if row >= 0 and row < self.list_sequence.count() - 1:
            item = self.list_sequence.takeItem(row)
            self.list_sequence.insertItem(row + 1, item)
            self.list_sequence.setCurrentRow(row + 1)

    def _seq_remove_selected(self):
        row = self.list_sequence.currentRow()
        if row >= 0:
            self.list_sequence.takeItem(row)

    def _get_sequence_commands(self):
        """Returns current sequence list as a Python list of strings."""
        return [self.list_sequence.item(i).text() for i in range(self.list_sequence.count())]

    def _on_mode_changed(self):
        """Updates visibility of form controls based on selected installation mode."""
        mode = self.combo_mode.currentData() if hasattr(self, 'combo_mode') else 'binary'
        if mode == 'source':
            self.lbl_exec.setVisible(False)
            self.combo_exec.setVisible(False)
            self.lbl_icon.setVisible(False)
            self.combo_icon.setVisible(False)
            self.lbl_build.setVisible(True)
            self.input_build.setVisible(True)
            self.seq_builder_container.setVisible(False)
        elif mode == 'script':
            self.lbl_exec.setVisible(True)
            self.combo_exec.setVisible(True)
            self.lbl_icon.setVisible(True)
            self.combo_icon.setVisible(True)
            self.lbl_build.setVisible(False)
            self.input_build.setVisible(False)
            self.seq_builder_container.setVisible(True)
        else:  # binary
            self.lbl_exec.setVisible(True)
            self.combo_exec.setVisible(True)
            self.lbl_icon.setVisible(True)
            self.combo_icon.setVisible(True)
            self.lbl_build.setVisible(False)
            self.input_build.setVisible(False)
            self.seq_builder_container.setVisible(False)
        
    def populate_config_form(self):
        filename = Path(self.tar_path).name
        for ext in ['.tar.gz', '.tar.xz', '.tar.bz2', '.tar', '.tgz']:
            if filename.lower().endswith(ext):
                filename = filename[:-len(ext)]
                break

        clean_name = filename.replace('-', ' ').replace('_', ' ').title()

        # Knowledge Base Ecosystem Badge
        if self.analysis_result.get('badge'):
            badge = self.analysis_result['badge']
            p_name = self.analysis_result.get('profile_name', '')
            self.lbl_ecosystem_badge.setText(f"{badge} — <b>{p_name}</b> detectado com regras inteligentes.")
            self.lbl_ecosystem_badge.setVisible(True)
        else:
            self.lbl_ecosystem_badge.setVisible(False)

        # Suggested Name / ID from Knowledge Base or Clean Filename
        suggested_name = self.analysis_result.get('suggested_name')
        if suggested_name:
            self.input_name.setText(suggested_name)
            self.auto_fill_id(suggested_name)
        else:
            self.input_name.setText(clean_name)
            self.auto_fill_id(clean_name)

        if self.analysis_result.get('suggested_id'):
            self.input_id.setText(self.analysis_result['suggested_id'])

        if self.analysis_result.get('suggested_category'):
            cat = self.analysis_result['suggested_category']
            idx = self.combo_category.findText(cat)
            if idx >= 0:
                self.combo_category.setCurrentIndex(idx)

        # CLI Scripts notification
        cli_scripts = self.analysis_result.get('cli_scripts', [])
        if cli_scripts:
            scripts_str = ", ".join([os.path.basename(s) for s in cli_scripts])
            self.lbl_cli_info.setText(f"💡 <b>Comandos CLI detectados:</b> <code>{scripts_str}</code> serão integrados ao PATH do terminal.")
            self.lbl_cli_info.setVisible(True)
        else:
            self.lbl_cli_info.setVisible(False)

        pkg_type = self.analysis_result.get('type', 'binary')
        all_scripts = self.analysis_result.get('all_scripts', [])

        # Sync Mode selector dropdown
        idx = self.combo_mode.findData(pkg_type)
        if idx >= 0:
            self.combo_mode.blockSignals(True)
            self.combo_mode.setCurrentIndex(idx)
            self.combo_mode.blockSignals(False)

        # Populate detected scripts panel for sequence builder
        self.list_detected_scripts.clear()
        self.list_sequence.clear()
        for sh in all_scripts:
            base = os.path.basename(sh)
            item = QListWidgetItem(f"📄 {base}  ({sh})")
            item.setData(Qt.UserRole, sh)
            item.setToolTip(sh)
            self.list_detected_scripts.addItem(item)

        best = self.analysis_result.get('install_script', '')
        if best:
            cmd = f"./{best}" if not best.startswith('./') else best
            self.list_sequence.addItem(cmd)

        self._on_mode_changed()

        self.combo_exec.clear()
        if self.analysis_result['executables']:
            self.combo_exec.addItems(self.analysis_result['executables'])
            self.combo_exec.setEnabled(True)
        else:
            self.combo_exec.addItem("Nenhum executável detectado")
            self.combo_exec.setEnabled(False)

        self.combo_icon.clear()
        self.combo_icon.addItem("Nenhum ícone (usar padrão do sistema)", "")
        for icon in self.analysis_result['icons']:
            name = os.path.basename(icon)
            self.combo_icon.addItem(f"{name} ({icon})", icon)
            
    def auto_fill_id(self, text):
        slug = "".join([c.lower() if c.isalnum() or c in ['-', '_'] else '-' for c in text])
        while '--' in slug:
            slug = slug.replace('--', '-')
        self.input_id.setText(slug.strip('-'))
        
    # --- STEP 3: INSTALLATION ---
    def create_step3_installation(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)
        
        title = QLabel("Instalando Aplicativo", page)
        title.setObjectName("StepTitle")
        layout.addWidget(title)
        
        self.install_status_lbl = QLabel("Extraindo arquivos e configurando atalhos...", page)
        self.install_status_lbl.setObjectName("StepDescription")
        layout.addWidget(self.install_status_lbl)
        
        self.progress_bar = QProgressBar(page)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        self.log_terminal = QTextEdit(page)
        self.log_terminal.setObjectName("TerminalLog")
        self.log_terminal.setReadOnly(True)
        layout.addWidget(self.log_terminal, 1)
        
        btn_layout = QHBoxLayout()
        self.btn_cancel_install = QPushButton("Cancelar", page)
        self.btn_cancel_install.clicked.connect(self.cancel_installation)
        btn_layout.addWidget(self.btn_cancel_install)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        self.stack.addWidget(page)
        
    def start_installation(self):
        if not self.input_name.text().strip():
            QMessageBox.warning(self, "Formulário Incompleto", "Por favor, preencha o Nome do Aplicativo.")
            return
        if not self.input_id.text().strip():
            QMessageBox.warning(self, "Formulário Incompleto", "Por favor, preencha o ID do Aplicativo.")
            return
            
        app_name = self.input_name.text().strip()
        app_id = self.input_id.text().strip()
        install_type = 'system' if self.radio_system.isChecked() else 'user'
        
        chosen_mode = self.combo_mode.currentData() if hasattr(self, 'combo_mode') else self.analysis_result['type']
        install_args = {
            'name': app_name,
            'id': app_id,
            'type': install_type,
            'mode': chosen_mode,
            'category': self.combo_category.currentText(),
            'wm_class': self.analysis_result.get('wm_class', app_id)
        }
        
        if install_args['mode'] == 'binary':
            selected_exec = self.combo_exec.currentText()
            if not selected_exec or selected_exec == "Nenhum executável detectado":
                ret = QMessageBox.question(
                    self, 
                    "Nenhum executável", 
                    "Atenção: Nenhum executável principal selecionado. Deseja prosseguir assim mesmo?",
                    QMessageBox.Yes | QMessageBox.No
                )
                if ret == QMessageBox.No:
                    return
                selected_exec = ""
                
            selected_icon = self.combo_icon.currentData()
            install_args['exec'] = selected_exec
            install_args['icon'] = selected_icon
        elif install_args['mode'] == 'script':
            import json
            seq = self._get_sequence_commands()
            if not seq:
                QMessageBox.warning(self, "Sequência Vazia", "Adicione pelo menos um script ou comando à sequência de instalação.")
                return
            selected_exec = self.combo_exec.currentText()
            if selected_exec == "Nenhum executável detectado":
                selected_exec = ""
            selected_icon = self.combo_icon.currentData()
            install_args['script_cmds'] = json.dumps(seq)  # JSON array string
            install_args['exec'] = selected_exec
            install_args['icon'] = selected_icon
        else:
            build_cmds = self.input_build.text().strip()
            if not build_cmds:
                QMessageBox.warning(self, "Formulário Incompleto", "Os comandos de compilação não podem estar vazios.")
                return
            install_args['build_cmds'] = build_cmds
            
        self.set_active_step(2)
        self.progress_bar.setValue(0)
        self.install_status_lbl.setText("Iniciando processo de instalação...")
        
        self.worker = InstallWorker(self.tar_path, install_args)
        self.worker.progress.connect(self.on_install_progress)
        self.worker.log.connect(self.on_install_log)
        self.worker.finished.connect(self.on_install_finished)
        self.worker.start()
        
    def on_install_progress(self, val):
        self.progress_bar.setValue(val)
        
    def on_install_log(self, text):
        self.log_terminal.append(text)
        self.log_terminal.ensureCursorVisible()
        
        if "Extraindo" in text:
            self.install_status_lbl.setText("Extraindo conteúdo do arquivo...")
        elif "Criando link" in text or "atalho" in text:
            self.install_status_lbl.setText("Criando links simbólicos e atalhos de menu...")
        elif "Compilando" in text or "compilação" in text:
            self.install_status_lbl.setText("Compilando código fonte (isso pode levar alguns minutos)...")
        elif "script" in text or "instalador" in text.lower():
            self.install_status_lbl.setText("Executando script de instalação...")
            
    def on_install_finished(self, success, error_msg):
        if success:
            self.set_active_step(3)
        else:
            self.install_status_lbl.setText("A instalação falhou.")
            QMessageBox.critical(self, "Falha na Instalação", f"Ocorreu um erro ao instalar o programa:\n{error_msg}")
            self.btn_cancel_install.setText("Voltar")
            
    def cancel_installation(self):
        if self.worker and self.worker.isRunning():
            ret = QMessageBox.question(
                self, 
                "Cancelar Instalação", 
                "Deseja realmente cancelar a instalação em andamento?",
                QMessageBox.Yes | QMessageBox.No
            )
            if ret == QMessageBox.Yes:
                if self.worker.process:
                    self.worker.process.terminate()
                self.worker.terminate()
                self.worker.wait()
                self.set_active_step(1)
        else:
            self.set_active_step(1)
            self.btn_cancel_install.setText("Cancelar")
            
    # --- STEP 4: SUCCESS ---
    def create_step4_success(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(30, 50, 30, 50)
        layout.setSpacing(25)
        layout.setAlignment(Qt.AlignCenter)
        
        success_icon = QLabel(page)
        success_icon.setText("✅")
        success_icon.setStyleSheet("font-size: 72px;")
        success_icon.setAlignment(Qt.AlignCenter)
        layout.addWidget(success_icon)
        
        title = QLabel("Instalação Concluída!", page)
        title.setObjectName("StepTitle")
        title.setStyleSheet("font-size: 24px;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        desc = QLabel("O aplicativo foi instalado com sucesso. Você pode iniciá-lo usando o menu do seu sistema ou executando o atalho criado.", page)
        desc.setObjectName("StepDescription")
        desc.setStyleSheet("font-size: 14px;")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)
        
        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignCenter)
        btn_layout.setSpacing(15)
        
        self.btn_launch = QPushButton("Iniciar Aplicativo", page)
        self.btn_launch.setObjectName("PrimaryButton")
        self.btn_launch.setMinimumWidth(180)
        self.btn_launch.clicked.connect(self.launch_installed_app)
        
        self.btn_done = QPushButton("Fechar", page)
        self.btn_done.setMinimumWidth(120)
        self.btn_done.clicked.connect(self.close)
        
        btn_layout.addWidget(self.btn_launch)
        btn_layout.addWidget(self.btn_done)
        
        layout.addLayout(btn_layout)
        self.stack.addWidget(page)
        
    def launch_installed_app(self):
        app_id = self.input_id.text().strip()
        install_type = 'system' if self.radio_system.isChecked() else 'user'
        
        if install_type == 'system':
            cmd_path = Path("/usr/local/bin") / app_id
        else:
            cmd_path = Path.home() / ".local" / "bin" / app_id
            
        if cmd_path.exists():
            try:
                subprocess.Popen([str(cmd_path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                self.close()
            except Exception as e:
                QMessageBox.warning(self, "Falha ao Iniciar", f"Não foi possível iniciar o aplicativo:\n{e}")
        else:
            QMessageBox.warning(self, "Atalho Não Encontrado", f"O atalho do executável em {cmd_path} não foi localizado.")

    # --- MANAGEMENT PAGE ---
    def create_manage_page(self):
        self.manage_page = QWidget()
        layout = QVBoxLayout(self.manage_page)
        layout.setContentsMargins(30, 20, 30, 30)
        layout.setSpacing(15)
        
        title = QLabel("Gerenciar Programas Instalados", self.manage_page)
        title.setObjectName("StepTitle")
        layout.addWidget(title)
        
        desc = QLabel("Visualize atalhos, altere ícones ou repare ícones corrompidos dos programas instalados pelo Instarller.", self.manage_page)
        desc.setObjectName("StepDescription")
        layout.addWidget(desc)
        
        # Combo selection layout
        sel_layout = QHBoxLayout()
        sel_lbl = QLabel("Selecione o Programa:", self.manage_page)
        sel_lbl.setObjectName("FormLabel")
        self.combo_installed_apps = QComboBox(self.manage_page)
        self.combo_installed_apps.currentIndexChanged.connect(self.on_manage_app_selected)
        
        self.btn_refresh_apps = QPushButton("🔄 Atualizar Lista", self.manage_page)
        self.btn_refresh_apps.clicked.connect(self.refresh_installed_apps)
        
        sel_layout.addWidget(sel_lbl)
        sel_layout.addWidget(self.combo_installed_apps, 1)
        sel_layout.addWidget(self.btn_refresh_apps)
        layout.addLayout(sel_layout)
        
        # Details Card Container
        self.manage_card = QFrame(self.manage_page)
        self.manage_card.setObjectName("ContentCard")
        card_layout = QHBoxLayout(self.manage_card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(20)
        
        # Left Panel (Icon Preview & Status)
        icon_preview_layout = QVBoxLayout()
        icon_preview_layout.setAlignment(Qt.AlignTop | Qt.AlignCenter)
        
        self.lbl_manage_icon = QLabel(self.manage_card)
        self.lbl_manage_icon.setFixedSize(96, 96)
        self.lbl_manage_icon.setAlignment(Qt.AlignCenter)
        self.lbl_manage_icon.setStyleSheet("border: 1px solid #27272a; border-radius: 8px; background-color: #121214;")
        icon_preview_layout.addWidget(self.lbl_manage_icon)
        
        self.lbl_icon_status = QLabel("", self.manage_card)
        self.lbl_icon_status.setObjectName("IconErrorText")
        self.lbl_icon_status.setWordWrap(True)
        self.lbl_icon_status.setAlignment(Qt.AlignCenter)
        icon_preview_layout.addWidget(self.lbl_icon_status)
        
        card_layout.addLayout(icon_preview_layout, 1)
        
        # Right Panel (Info fields & buttons)
        info_layout = QVBoxLayout()
        info_layout.setSpacing(10)
        
        self.form_details = QFormLayout()
        self.form_details.setSpacing(8)
        self.form_details.setLabelAlignment(Qt.AlignLeft)
        
        self.lbl_detail_name = QLabel("", self.manage_card)
        self.lbl_detail_name.setStyleSheet("color: #ffffff; font-weight: bold;")
        self.form_details.addRow(QLabel("Nome:", self.manage_card), self.lbl_detail_name)
        
        self.lbl_detail_id = QLabel("", self.manage_card)
        self.lbl_detail_id.setStyleSheet("color: #a1a1aa;")
        self.form_details.addRow(QLabel("ID do App:", self.manage_card), self.lbl_detail_id)
        
        self.lbl_detail_exec = QLabel("", self.manage_card)
        self.lbl_detail_exec.setStyleSheet("color: #a1a1aa;")
        self.lbl_detail_exec.setWordWrap(True)
        self.form_details.addRow(QLabel("Executável:", self.manage_card), self.lbl_detail_exec)
        
        self.lbl_detail_dir = QLabel("", self.manage_card)
        self.lbl_detail_dir.setStyleSheet("color: #a1a1aa;")
        self.lbl_detail_dir.setWordWrap(True)
        self.form_details.addRow(QLabel("Pasta de Instalação:", self.manage_card), self.lbl_detail_dir)
        
        info_layout.addLayout(self.form_details)
        
        # Separator line
        line = QFrame(self.manage_card)
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        line.setStyleSheet("background-color: #27272a;")
        info_layout.addWidget(line)

        # ── Icon Actions ────────────────────────────────────────────────────────
        icon_action_title = QLabel("Ações de Ícone", self.manage_card)
        icon_action_title.setStyleSheet("color: #ffffff; font-weight: bold; font-size: 14px;")
        info_layout.addWidget(icon_action_title)

        btn_action_layout = QHBoxLayout()
        self.btn_select_custom_icon = QPushButton("Escolher Ícone Personalizado...", self.manage_card)
        self.btn_select_custom_icon.clicked.connect(self.on_select_custom_icon)
        
        self.btn_repair_icons = QPushButton("🔍 Reparar Ícones na Pasta", self.manage_card)
        self.btn_repair_icons.setObjectName("PrimaryButton")
        self.btn_repair_icons.clicked.connect(self.on_repair_icons_clicked)
        
        btn_action_layout.addWidget(self.btn_select_custom_icon)
        btn_action_layout.addWidget(self.btn_repair_icons)
        info_layout.addLayout(btn_action_layout)

        # Icon repair panel (hidden until scan)
        self.repair_panel = QFrame(self.manage_card)
        self.repair_panel.setObjectName("RepairBox")
        self.repair_panel.setVisible(False)
        rep_layout = QVBoxLayout(self.repair_panel)
        rep_title = QLabel("Ícones encontrados no diretório do app:", self.repair_panel)
        rep_title.setStyleSheet("color: #e4e4e7; font-weight: 500;")
        rep_layout.addWidget(rep_title)
        combo_layout = QHBoxLayout()
        self.combo_found_icons = QComboBox(self.repair_panel)
        self.combo_found_icons.currentIndexChanged.connect(self.on_found_icon_preview_changed)
        self.btn_save_found_icon = QPushButton("Aplicar Ícone", self.repair_panel)
        self.btn_save_found_icon.setObjectName("PrimaryButton")
        self.btn_save_found_icon.clicked.connect(self.on_apply_found_icon)
        combo_layout.addWidget(self.combo_found_icons, 1)
        combo_layout.addWidget(self.btn_save_found_icon)
        rep_layout.addLayout(combo_layout)
        info_layout.addWidget(self.repair_panel)

        # ── Executable Actions ───────────────────────────────────────────────────
        exec_action_title = QLabel("Ações do Executável", self.manage_card)
        exec_action_title.setStyleSheet("color: #ffffff; font-weight: bold; font-size: 14px; margin-top: 10px;")
        info_layout.addWidget(exec_action_title)

        exec_btn_layout = QHBoxLayout()
        self.btn_select_custom_exec = QPushButton("📂 Escolher Executável...", self.manage_card)
        self.btn_select_custom_exec.clicked.connect(self.on_select_custom_exec)
        self.btn_scan_execs = QPushButton("🔍 Detectar Executáveis na Pasta", self.manage_card)
        self.btn_scan_execs.setObjectName("PrimaryButton")
        self.btn_scan_execs.clicked.connect(self.on_scan_execs_clicked)
        exec_btn_layout.addWidget(self.btn_select_custom_exec)
        exec_btn_layout.addWidget(self.btn_scan_execs)
        info_layout.addLayout(exec_btn_layout)

        # Exec repair panel (hidden until scan)
        self.exec_repair_panel = QFrame(self.manage_card)
        self.exec_repair_panel.setObjectName("RepairBox")
        self.exec_repair_panel.setVisible(False)
        e_rep_layout = QVBoxLayout(self.exec_repair_panel)
        e_rep_title = QLabel("Executáveis encontrados na pasta do app:", self.exec_repair_panel)
        e_rep_title.setStyleSheet("color: #e4e4e7; font-weight: 500;")
        e_rep_layout.addWidget(e_rep_title)
        e_combo_layout = QHBoxLayout()
        self.combo_found_execs = QComboBox(self.exec_repair_panel)
        self.btn_apply_exec = QPushButton("Definir como Executável", self.exec_repair_panel)
        self.btn_apply_exec.setObjectName("PrimaryButton")
        self.btn_apply_exec.clicked.connect(self.on_apply_found_exec)
        e_combo_layout.addWidget(self.combo_found_execs, 1)
        e_combo_layout.addWidget(self.btn_apply_exec)
        e_rep_layout.addLayout(e_combo_layout)
        info_layout.addWidget(self.exec_repair_panel)

        # ── Program Actions ──────────────────────────────────────────────────────
        prog_action_title = QLabel("Ações do Programa", self.manage_card)
        prog_action_title.setStyleSheet("color: #ffffff; font-weight: bold; font-size: 14px; margin-top: 10px;")
        info_layout.addWidget(prog_action_title)

        prog_btn_layout = QHBoxLayout()
        self.btn_uninstall = QPushButton("🗑️ Desinstalar Programa", self.manage_card)
        self.btn_uninstall.setObjectName("DestructiveButton")
        self.btn_uninstall.clicked.connect(self.on_uninstall_clicked)
        prog_btn_layout.addWidget(self.btn_uninstall)
        prog_btn_layout.addStretch()
        info_layout.addLayout(prog_btn_layout)
        
        self.repair_panel.setVisible(False)
        rep_layout = QVBoxLayout(self.repair_panel)
        
        rep_title = QLabel("Ícones encontrados no diretório do app:", self.repair_panel)
        rep_title.setStyleSheet("color: #e4e4e7; font-weight: 500;")
        rep_layout.addWidget(rep_title)
        
        combo_layout = QHBoxLayout()
        self.combo_found_icons = QComboBox(self.repair_panel)
        self.combo_found_icons.currentIndexChanged.connect(self.on_found_icon_preview_changed)
        
        self.btn_save_found_icon = QPushButton("Aplicar Ícone", self.repair_panel)
        self.btn_save_found_icon.setObjectName("PrimaryButton")
        self.btn_save_found_icon.clicked.connect(self.on_apply_found_icon)
        
        combo_layout.addWidget(self.combo_found_icons, 1)
        combo_layout.addWidget(self.btn_save_found_icon)
        rep_layout.addLayout(combo_layout)
        
        info_layout.addWidget(self.repair_panel)
        card_layout.addLayout(info_layout, 2)
        layout.addWidget(self.manage_card, 1)

    def refresh_installed_apps(self):
        self.combo_installed_apps.clear()
        self.combo_found_icons.clear()
        self.repair_panel.setVisible(False)
        self.exec_repair_panel.setVisible(False)
        
        from installer_engine import InstallerEngine
        engine = InstallerEngine()
        self.installed_apps = engine.list_installed_apps()
        
        if self.installed_apps:
            for app in self.installed_apps:
                loc = "Local" if app['type'] == 'user' else "Sistema"
                self.combo_installed_apps.addItem(f"{app['name']} ({loc})", app)
            self.combo_installed_apps.setEnabled(True)
            self.btn_select_custom_icon.setEnabled(True)
            self.btn_repair_icons.setEnabled(True)
            self.btn_uninstall.setEnabled(True)
            self.btn_select_custom_exec.setEnabled(True)
            self.btn_scan_execs.setEnabled(True)
        else:
            self.combo_installed_apps.addItem("Nenhum aplicativo instalado por Instarller detectado")
            self.combo_installed_apps.setEnabled(False)
            self.btn_select_custom_icon.setEnabled(False)
            self.btn_repair_icons.setEnabled(False)
            self.btn_uninstall.setEnabled(False)
            self.btn_select_custom_exec.setEnabled(False)
            self.btn_scan_execs.setEnabled(False)
            self.clear_manage_details()
            
    def clear_manage_details(self):
        self.lbl_detail_name.setText("")
        self.lbl_detail_id.setText("")
        self.lbl_detail_exec.setText("")
        self.lbl_detail_dir.setText("")
        self.lbl_icon_status.setText("")
        self.update_manage_icon_preview(None)
        
    def on_manage_app_selected(self, index):
        if index < 0 or index >= len(self.installed_apps):
            return
            
        app = self.installed_apps[index]
        self.lbl_detail_name.setText(app['name'])
        self.lbl_detail_id.setText(app['id'])
        self.lbl_detail_exec.setText(app['exec'])
        self.lbl_detail_dir.setText(app['install_dir'] if app['install_dir'] else "Não detectado")
        
        # Check current icon
        icon_path = app['icon']
        if icon_path:
            p = Path(icon_path)
            if p.is_absolute():
                if p.exists():
                    self.lbl_icon_status.setText("")
                    self.update_manage_icon_preview(icon_path)
                else:
                    self.lbl_icon_status.setText("⚠️ Ícone ausente do disco!")
                    self.lbl_icon_status.setStyleSheet("color: #ef4444; font-weight: bold;")
                    self.update_manage_icon_preview(None)
            else:
                self.lbl_icon_status.setText("ℹ️ Ícone temático do sistema")
                self.lbl_icon_status.setStyleSheet("color: #a1a1aa;")
                self.update_manage_icon_preview(icon_path)
        else:
            self.lbl_icon_status.setText("❓ Sem ícone configurado")
            self.lbl_icon_status.setStyleSheet("color: #71717a;")
            self.update_manage_icon_preview(None)
            
        self.repair_panel.setVisible(False)
        self.exec_repair_panel.setVisible(False)
        
    def update_manage_icon_preview(self, path):
        if not path:
            self.lbl_manage_icon.setPixmap(QPixmap())
            self.lbl_manage_icon.setText("❓")
            self.lbl_manage_icon.setStyleSheet("font-size: 32px; border: 1px solid #27272a; border-radius: 8px; background-color: #121214; color: #a1a1aa;")
            return
            
        p = Path(path)
        if p.exists() and p.is_file():
            pixmap = QPixmap(str(p))
            if not pixmap.isNull():
                self.lbl_manage_icon.setText("")
                self.lbl_manage_icon.setPixmap(pixmap.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                self.lbl_manage_icon.setStyleSheet("border: 1px solid #27272a; border-radius: 8px; background-color: #18181c;")
            else:
                self.lbl_manage_icon.setPixmap(QPixmap())
                self.lbl_manage_icon.setText("❌")
                self.lbl_manage_icon.setStyleSheet("font-size: 32px; border: 1px solid #27272a; border-radius: 8px; background-color: #121214; color: #ef4444;")
        else:
            qicon = QIcon.fromTheme(path)
            if not qicon.isNull():
                pixmap = qicon.pixmap(80, 80)
                self.lbl_manage_icon.setText("")
                self.lbl_manage_icon.setPixmap(pixmap)
                self.lbl_manage_icon.setStyleSheet("border: 1px solid #27272a; border-radius: 8px; background-color: #18181c;")
            else:
                self.lbl_manage_icon.setPixmap(QPixmap())
                self.lbl_manage_icon.setText("⚠️")
                self.lbl_manage_icon.setStyleSheet("font-size: 32px; border: 1px solid #27272a; border-radius: 8px; background-color: #121214; color: #f59e0b;")

    def on_select_custom_icon(self):
        index = self.combo_installed_apps.currentIndex()
        if index < 0 or index >= len(self.installed_apps):
            return
        app = self.installed_apps[index]
        
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar nova imagem de ícone",
            "",
            "Imagens (*.png *.svg *.jpg *.jpeg)"
        )
        if path:
            self.save_app_icon(app['desktop_file'], path, app['type'] == 'system')

    def on_select_custom_exec(self):
        """Lets the user browse for a new executable file directly."""
        index = self.combo_installed_apps.currentIndex()
        if index < 0 or index >= len(self.installed_apps):
            return
        app = self.installed_apps[index]

        install_dir = app.get('install_dir', '') or ''
        start_dir = install_dir if install_dir and os.path.exists(install_dir) else ''

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar novo executável",
            start_dir,
            "Todos os arquivos (*)"
        )
        if path:
            self.save_app_exec(app['desktop_file'], path, app['type'] == 'system')

    def on_scan_execs_clicked(self):
        """Scans the install folder for executables and populates the exec repair panel."""
        index = self.combo_installed_apps.currentIndex()
        if index < 0 or index >= len(self.installed_apps):
            return
        app = self.installed_apps[index]

        folder = app['install_dir']
        if not folder or not os.path.exists(folder):
            QMessageBox.warning(self, "Diretório Indisponível", "A pasta de instalação deste aplicativo não pôde ser determinada.")
            return

        from installer_engine import InstallerEngine
        engine = InstallerEngine()
        found = engine.scan_folder_for_executables(folder)

        if found:
            self.combo_found_execs.clear()
            self.combo_found_execs.addItems(found)
            self.exec_repair_panel.setVisible(True)
        else:
            QMessageBox.information(self, "Nenhum Executável Encontrado",
                f"Nenhum arquivo executável foi encontrado em:\n{folder}")

    def on_apply_found_exec(self):
        app_index = self.combo_installed_apps.currentIndex()
        if app_index < 0 or app_index >= len(self.installed_apps):
            return
        app = self.installed_apps[app_index]

        selected_exec = self.combo_found_execs.currentText()
        if selected_exec:
            self.save_app_exec(app['desktop_file'], selected_exec, app['type'] == 'system')
            self.exec_repair_panel.setVisible(False)
            
    def on_repair_icons_clicked(self):
        index = self.combo_installed_apps.currentIndex()
        if index < 0 or index >= len(self.installed_apps):
            return
        app = self.installed_apps[index]
        
        folder = app['install_dir']
        if not folder or not os.path.exists(folder):
            QMessageBox.warning(self, "Diretório Indisponível", "A pasta de instalação deste aplicativo não pôde ser determinada para varredura de ícones.")
            return
            
        from installer_engine import InstallerEngine
        engine = InstallerEngine()
        found = engine.scan_folder_for_icons(folder)
        
        if found:
            self.combo_found_icons.clear()
            self.combo_found_icons.addItems(found)
            self.repair_panel.setVisible(True)
            self.on_found_icon_preview_changed(0)
        else:
            QMessageBox.information(self, "Nenhum Ícone Encontrado", f"Nenhuma imagem (.png ou .svg) foi encontrada dentro de:\n{folder}")
            
    def on_found_icon_preview_changed(self, index):
        path = self.combo_found_icons.currentText()
        if path:
            self.update_manage_icon_preview(path)
            
    def on_apply_found_icon(self):
        app_index = self.combo_installed_apps.currentIndex()
        if app_index < 0 or app_index >= len(self.installed_apps):
            return
        app = self.installed_apps[app_index]
        
        selected_icon = self.combo_found_icons.currentText()
        if selected_icon:
            self.save_app_icon(app['desktop_file'], selected_icon, app['type'] == 'system')
            self.repair_panel.setVisible(False)
            
    def save_app_icon(self, desktop_file, icon_path, is_system):
        if is_system:
            engine_dir = os.path.dirname(os.path.abspath(__file__))
            engine_script = os.path.join(engine_dir, 'installer_engine.py')
            cmd = ['pkexec', 'python3', engine_script, '--action', 'update-icon', '--desktop', desktop_file, '--icon', icon_path]
            try:
                QApplication.setOverrideCursor(Qt.WaitCursor)
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                QApplication.restoreOverrideCursor()
                
                if res.returncode == 0:
                    QMessageBox.information(self, "Sucesso", "Ícone de atalho de sistema atualizado com sucesso!")
                    self.refresh_installed_apps()
                else:
                    QMessageBox.critical(self, "Falha na Atualização", f"Erro ao atualizar ícone com privilégios:\n{res.stderr or res.stdout}")
            except Exception as e:
                QApplication.restoreOverrideCursor()
                QMessageBox.critical(self, "Erro de Execução", f"Falha ao rodar pkexec: {e}")
        else:
            from installer_engine import InstallerEngine
            engine = InstallerEngine()
            success, err = engine.update_app_icon(desktop_file, icon_path)
            if success:
                QMessageBox.information(self, "Sucesso", "Ícone atualizado com sucesso!")
                self.refresh_installed_apps()
            else:
                QMessageBox.critical(self, "Erro ao Gravar", f"Não foi possível modificar o arquivo do atalho:\n{err}")

    def save_app_exec(self, desktop_file, exec_path, is_system):
        """Saves a new executable path into the desktop file."""
        if is_system:
            engine_dir = os.path.dirname(os.path.abspath(__file__))
            engine_script = os.path.join(engine_dir, 'installer_engine.py')
            cmd = ['pkexec', 'python3', engine_script,
                   '--action', 'update-exec',
                   '--desktop', desktop_file,
                   '--exec', exec_path]
            try:
                QApplication.setOverrideCursor(Qt.WaitCursor)
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                QApplication.restoreOverrideCursor()
                if res.returncode == 0:
                    QMessageBox.information(self, "Sucesso", "Executável do atalho de sistema atualizado com sucesso!")
                    self.refresh_installed_apps()
                else:
                    QMessageBox.critical(self, "Falha na Atualização",
                        f"Erro ao atualizar executável com privilégios:\n{res.stderr or res.stdout}")
            except Exception as e:
                QApplication.restoreOverrideCursor()
                QMessageBox.critical(self, "Erro de Execução", f"Falha ao rodar pkexec: {e}")
        else:
            from installer_engine import InstallerEngine
            engine = InstallerEngine()
            success, err = engine.update_app_exec(desktop_file, exec_path)
            if success:
                QMessageBox.information(self, "Sucesso", "Executável atualizado com sucesso!")
                self.refresh_installed_apps()
            else:
                QMessageBox.critical(self, "Erro ao Gravar",
                    f"Não foi possível modificar o arquivo do atalho:\n{err}")

    def on_uninstall_clicked(self):
        index = self.combo_installed_apps.currentIndex()
        if index < 0 or index >= len(self.installed_apps):
            return
        app = self.installed_apps[index]
        
        ret = QMessageBox.question(
            self,
            "Desinstalar Programa",
            f"Deseja realmente desinstalar '{app['name']}'?\nTodos os arquivos instalados e o atalho do menu serão removidos permanentemente.",
            QMessageBox.Yes | QMessageBox.No
        )
        if ret != QMessageBox.Yes:
            return
            
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            
            if app['type'] == 'system':
                # For system uninstall, we must use pkexec
                engine_dir = os.path.dirname(os.path.abspath(__file__))
                engine_script = os.path.join(engine_dir, 'installer_engine.py')
                cmd = ['pkexec', 'python3', engine_script, '--action', 'uninstall', '--desktop', app['desktop_file']]
                
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                QApplication.restoreOverrideCursor()
                
                if res.returncode == 0:
                    QMessageBox.information(self, "Sucesso", "Programa desinstalado com sucesso!")
                    self.refresh_installed_apps()
                else:
                    QMessageBox.critical(self, "Falha na Desinstalação", f"Erro ao desinstalar o programa com privilégios:\n{res.stderr or res.stdout}")
            else:
                # For local user uninstall
                from installer_engine import InstallerEngine
                engine = InstallerEngine()
                success, err = engine.uninstall_app(app['desktop_file'])
                QApplication.restoreOverrideCursor()
                
                if success:
                    QMessageBox.information(self, "Sucesso", "Programa desinstalado com sucesso!")
                    self.refresh_installed_apps()
                else:
                    QMessageBox.critical(self, "Erro ao Desinstalar", f"Não foi possível desinstalar o programa:\n{err}")
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "Erro de Execução", f"Ocorreu um erro durante a desinstalação:\n{e}")

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Instarller")
    app.setApplicationDisplayName("Instarller")
    try:
        app.setDesktopFileName("instarller.desktop")
    except Exception:
        pass
    app.setWindowIcon(QIcon("/usr/share/pixmaps/instarller.png"))
    app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    window = InstarllerApp()
    window.setWindowIcon(QIcon("/usr/share/pixmaps/instarller.png"))
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
