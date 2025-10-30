"""
First run wizard for initial configuration
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QLineEdit, QCheckBox, QComboBox,
    QGroupBox, QFormLayout
)
from PySide6.QtCore import Qt
import subprocess
import os


class FirstRunWizard(QDialog):
    """First run configuration wizard"""
    
    def __init__(self, config_manager):
        super().__init__()
        
        self.config_manager = config_manager
        self.config = config_manager._get_default_config()
        
        self.setWindowTitle("TimeTaskTray - First Run Setup")
        self.setModal(True)
        self.setMinimumWidth(500)
        
        self.setup_ui()
        self.check_dependencies()
    
    def setup_ui(self):
        """Setup wizard UI"""
        layout = QVBoxLayout()
        
        # Welcome message
        welcome_label = QLabel(
            "<h2>Welcome to TimeTaskTray</h2>"
            "<p>This wizard will help you configure the application.</p>"
        )
        welcome_label.setWordWrap(True)
        layout.addWidget(welcome_label)
        
        # Dependencies section
        deps_group = QGroupBox("Dependencies")
        deps_layout = QVBoxLayout()
        
        self.task_status_label = QLabel()
        self.time_status_label = QLabel()
        deps_layout.addWidget(self.task_status_label)
        deps_layout.addWidget(self.time_status_label)
        
        deps_group.setLayout(deps_layout)
        layout.addWidget(deps_group)
        
        # KDE Wayland notice
        if self._is_kde_wayland():
            kde_notice = QLabel(
                "<b>KDE Plasma (Wayland) Detected</b><br>"
                "Window rules will be automatically configured to keep "
                "the floating window always on top."
            )
            kde_notice.setWordWrap(True)
            kde_notice.setStyleSheet("background-color: #e3f2fd; padding: 10px; border-radius: 5px;")
            layout.addWidget(kde_notice)
        
        # Configuration section
        config_group = QGroupBox("Configuration")
        config_layout = QFormLayout()
        
        # Window position
        self.position_combo = QComboBox()
        self.position_combo.addItems(["Top", "Bottom", "Float"])
        self.position_combo.setCurrentText("Top")
        config_layout.addRow("Window Position:", self.position_combo)
        
        # Display options
        self.show_time_check = QCheckBox("Show elapsed time")
        self.show_time_check.setChecked(True)
        config_layout.addRow("", self.show_time_check)
        
        self.show_tags_check = QCheckBox("Show tags")
        self.show_tags_check.setChecked(True)
        config_layout.addRow("", self.show_tags_check)
        
        self.show_task_check = QCheckBox("Show task name")
        self.show_task_check.setChecked(True)
        config_layout.addRow("", self.show_task_check)
        
        config_group.setLayout(config_layout)
        layout.addWidget(config_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.skip_button = QPushButton("Skip")
        self.skip_button.clicked.connect(self.on_skip)
        button_layout.addWidget(self.skip_button)
        
        button_layout.addStretch()
        
        self.finish_button = QPushButton("Finish")
        self.finish_button.clicked.connect(self.on_finish)
        button_layout.addWidget(self.finish_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def check_dependencies(self):
        """Check if required dependencies are installed"""
        # Check taskwarrior
        try:
            result = subprocess.run(
                ['task', '--version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                self.task_status_label.setText(f"✅ Taskwarrior found: {version}")
                self.task_status_label.setStyleSheet("color: green;")
            else:
                self.task_status_label.setText("❌ Taskwarrior not found")
                self.task_status_label.setStyleSheet("color: red;")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            self.task_status_label.setText("❌ Taskwarrior not found")
            self.task_status_label.setStyleSheet("color: red;")
        
        # Check timewarrior
        try:
            result = subprocess.run(
                ['timew', '--version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                self.time_status_label.setText(f"✅ Timewarrior found: {version}")
                self.time_status_label.setStyleSheet("color: green;")
            else:
                self.time_status_label.setText("❌ Timewarrior not found")
                self.time_status_label.setStyleSheet("color: red;")
        except (subprocess.TimeoutExpired, FileNotFoundError):
            self.time_status_label.setText("❌ Timewarrior not found")
            self.time_status_label.setStyleSheet("color: red;")
    
    def _is_kde_wayland(self) -> bool:
        """Check if running on KDE Plasma with Wayland"""
        desktop = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
        session_type = os.environ.get('XDG_SESSION_TYPE', '').lower()
        
        is_kde = 'kde' in desktop or 'plasma' in desktop
        is_wayland = session_type == 'wayland'
        
        return is_kde and is_wayland
    
    def on_skip(self):
        """Skip wizard and use defaults"""
        self.config.first_run_complete = True
        self.config_manager.save_config(self.config)
        self.accept()
    
    def on_finish(self):
        """Save configuration and close wizard"""
        # Apply configuration from UI
        position_map = {
            "Top": "top",
            "Bottom": "bottom",
            "Float": "float"
        }
        self.config.window.position = position_map[self.position_combo.currentText()]
        
        self.config.display.show_elapsed_time = self.show_time_check.isChecked()
        self.config.display.show_tags = self.show_tags_check.isChecked()
        self.config.display.show_task_name = self.show_task_check.isChecked()
        
        self.config.first_run_complete = True
        
        # Save configuration
        self.config_manager.save_config(self.config)
        
        self.accept()
