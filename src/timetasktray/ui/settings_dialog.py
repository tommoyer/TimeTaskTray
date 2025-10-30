"""
Settings dialog for configuration
"""
import os
import subprocess

from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPushButton, QSpinBox, QTabWidget,
                               QVBoxLayout, QWidget)


class SettingsDialog(QDialog):
    """Settings configuration dialog"""
    
    def __init__(self, config_manager):
        super().__init__()
        
        self.config_manager = config_manager
        self.config = config_manager.load_config()
        
        self.setWindowTitle("Settings")
        self.setModal(True)
        self.setMinimumWidth(500)
        self.setMinimumHeight(400)
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup settings UI"""
        layout = QVBoxLayout()
        
        # Tab widget
        tabs = QTabWidget()
        
        # Basic tab
        basic_tab = self.create_basic_tab()
        tabs.addTab(basic_tab, "Basic")
        
        # Advanced tab
        advanced_tab = self.create_advanced_tab()
        tabs.addTab(advanced_tab, "Advanced")
        
        layout.addWidget(tabs)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        
        save_button = QPushButton("Save")
        save_button.clicked.connect(self.on_save)
        button_layout.addWidget(save_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def create_basic_tab(self) -> QWidget:
        """Create basic settings tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Display settings
        display_group = QGroupBox("Display Options")
        display_layout = QFormLayout()
        
        self.show_time_check = QCheckBox()
        self.show_time_check.setChecked(self.config.display.show_elapsed_time)
        display_layout.addRow("Show elapsed time:", self.show_time_check)
        
        self.show_tags_check = QCheckBox()
        self.show_tags_check.setChecked(self.config.display.show_tags)
        display_layout.addRow("Show tags:", self.show_tags_check)
        
        self.show_task_check = QCheckBox()
        self.show_task_check.setChecked(self.config.display.show_task_name)
        display_layout.addRow("Show task name:", self.show_task_check)
        
        self.icon_only_check = QCheckBox()
        self.icon_only_check.setChecked(self.config.display.show_icon_only)
        display_layout.addRow("Icon only mode:", self.icon_only_check)
        
        display_group.setLayout(display_layout)
        layout.addWidget(display_group)
        
        # Window settings
        window_group = QGroupBox("Window Settings")
        window_layout = QFormLayout()
        
        self.position_combo = QComboBox()
        self.position_combo.addItems(["Top", "Bottom", "Float"])
        position_map = {"top": "Top", "bottom": "Bottom", "float": "Float"}
        self.position_combo.setCurrentText(position_map.get(self.config.window.position, "Top"))
        window_layout.addRow("Window position:", self.position_combo)
        
        self.always_on_top_check = QCheckBox()
        self.always_on_top_check.setChecked(self.config.window.always_on_top)
        window_layout.addRow("Always on top:", self.always_on_top_check)
        
        self.width_spin = QSpinBox()
        self.width_spin.setRange(200, 800)
        self.width_spin.setValue(self.config.window.width)
        window_layout.addRow("Window width:", self.width_spin)
        
        self.height_spin = QSpinBox()
        self.height_spin.setRange(50, 400)
        self.height_spin.setValue(self.config.window.height)
        window_layout.addRow("Window height:", self.height_spin)
        
        window_group.setLayout(window_layout)
        layout.addWidget(window_group)
        
        # KDE Wayland window rules
        if self._is_kde_wayland():
            kde_group = QGroupBox("KDE Wayland Settings")
            kde_layout = QVBoxLayout()
            
            kde_info = QLabel(
                "On KDE Plasma with Wayland, window rules are required for "
                "the floating window to stay on top."
            )
            kde_info.setWordWrap(True)
            kde_layout.addWidget(kde_info)
            
            self.create_rules_button = QPushButton("Create/Update Window Rules")
            self.create_rules_button.clicked.connect(self.on_create_window_rules)
            kde_layout.addWidget(self.create_rules_button)
            
            self.rules_status_label = QLabel("")
            self.rules_status_label.setWordWrap(True)
            kde_layout.addWidget(self.rules_status_label)
            
            # Check current rule status
            self._update_rules_status()
            
            kde_group.setLayout(kde_layout)
            layout.addWidget(kde_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_advanced_tab(self) -> QWidget:
        """Create advanced settings tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Paths
        paths_group = QGroupBox("Application Paths")
        paths_layout = QFormLayout()
        
        self.task_path_edit = QLineEdit()
        self.task_path_edit.setText(self.config.taskwarrior_path)
        paths_layout.addRow("Taskwarrior command:", self.task_path_edit)
        
        self.time_path_edit = QLineEdit()
        self.time_path_edit.setText(self.config.timewarrior_path)
        paths_layout.addRow("Timewarrior command:", self.time_path_edit)
        
        paths_group.setLayout(paths_layout)
        layout.addWidget(paths_group)
        
        # Update interval
        update_group = QGroupBox("Update Settings")
        update_layout = QFormLayout()
        
        self.update_interval_spin = QSpinBox()
        self.update_interval_spin.setRange(100, 10000)
        self.update_interval_spin.setSingleStep(100)
        self.update_interval_spin.setValue(self.config.update_interval)
        self.update_interval_spin.setSuffix(" ms")
        update_layout.addRow("Update interval:", self.update_interval_spin)
        
        update_group.setLayout(update_layout)
        layout.addWidget(update_group)
        
        # Shortcuts
        shortcuts_group = QGroupBox("Keyboard Shortcuts")
        shortcuts_layout = QFormLayout()
        
        self.toggle_shortcut_edit = QLineEdit()
        self.toggle_shortcut_edit.setText(self.config.shortcuts.toggle_window)
        shortcuts_layout.addRow("Toggle window:", self.toggle_shortcut_edit)
        
        shortcut_help = QLabel("Use format like: <Super>t, <Ctrl><Alt>t")
        shortcut_help.setWordWrap(True)
        shortcut_help.setStyleSheet("font-size: 10px; color: gray;")
        shortcuts_layout.addRow("", shortcut_help)
        
        shortcuts_group.setLayout(shortcuts_layout)
        layout.addWidget(shortcuts_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def on_save(self):
        """Save configuration"""
        # Update config from UI - Basic tab
        self.config.display.show_elapsed_time = self.show_time_check.isChecked()
        self.config.display.show_tags = self.show_tags_check.isChecked()
        self.config.display.show_task_name = self.show_task_check.isChecked()
        self.config.display.show_icon_only = self.icon_only_check.isChecked()
        
        position_map = {"Top": "top", "Bottom": "bottom", "Float": "float"}
        self.config.window.position = position_map[self.position_combo.currentText()]
        self.config.window.always_on_top = self.always_on_top_check.isChecked()
        self.config.window.width = self.width_spin.value()
        self.config.window.height = self.height_spin.value()
        
        # Advanced tab
        self.config.taskwarrior_path = self.task_path_edit.text()
        self.config.timewarrior_path = self.time_path_edit.text()
        self.config.update_interval = self.update_interval_spin.value()
        self.config.shortcuts.toggle_window = self.toggle_shortcut_edit.text()
        
        # Save to file
        if self.config_manager.save_config(self.config):
            self.accept()
        else:
            # Show error message
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self,
                "Save Error",
                "Failed to save configuration. Check logs for details."
            )
    
    def _is_kde_wayland(self) -> bool:
        """Check if running on KDE Plasma with Wayland"""
        
        # Prioritize XDG_SESSION_DESKTOP as it's often more accurate
        session_desktop = os.environ.get('XDG_SESSION_DESKTOP', '').lower()
        current_desktop = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
        session_type = os.environ.get('XDG_SESSION_TYPE', '').lower()
        
        # Check both variables, as session_desktop is 'kde' while current_desktop might be 'plasma'
        is_kde = 'kde' in session_desktop or 'plasma' in session_desktop or \
                'kde' in current_desktop or 'plasma' in current_desktop
                
        is_wayland = session_type == 'wayland'
    
        return is_kde and is_wayland
    
    def _update_rules_status(self):
        """Update the status label for KDE window rules"""
        if self._kde_rule_exists():
            self.rules_status_label.setText("✓ Window rules configured")
            self.rules_status_label.setStyleSheet("color: green;")
        else:
            self.rules_status_label.setText("⚠ Window rules not configured")
            self.rules_status_label.setStyleSheet("color: orange;")
    
    def _kde_rule_exists(self) -> bool:
        """Check if a KDE rule for TimeTaskTray already exists"""
        try:
            result = subprocess.run(
                'kreadconfig6 --file kwinrulesrc --group General --key count',
                shell=True,
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode != 0:
                return False
            
            count = int(result.stdout.strip() or '0')
            
            # Check each rule
            for i in range(1, count + 1):
                result = subprocess.run(
                    f'kreadconfig6 --file kwinrulesrc --group {i} --key Description',
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                if 'TimeTaskTray' in result.stdout:
                    return True
            
            return False
            
        except Exception:
            return False
    
    def on_create_window_rules(self):
        """Create or update KDE window rules"""
        try:
            # Find existing rule or get next number
            rule_num = self._find_timetasktray_rule()
            if rule_num is None:
                rule_num = self._get_next_kde_rule_number()
                is_new = True
            else:
                is_new = False
            
            # Create/update the rule
            commands = [
                f'kwriteconfig6 --file kwinrulesrc --group {rule_num} --key Description "TimeTaskTray Always On Top"',
                f'kwriteconfig6 --file kwinrulesrc --group {rule_num} --key title "TimeTaskTray"',
                f'kwriteconfig6 --file kwinrulesrc --group {rule_num} --key titlematch 1',
                f'kwriteconfig6 --file kwinrulesrc --group {rule_num} --key above true',
                f'kwriteconfig6 --file kwinrulesrc --group {rule_num} --key aboverule 2',
                f'kwriteconfig6 --file kwinrulesrc --group {rule_num} --key skiptaskbar true',
                f'kwriteconfig6 --file kwinrulesrc --group {rule_num} --key skiptaskbarrule 2',
                f'kwriteconfig6 --file kwinrulesrc --group {rule_num} --key skippager true',
                f'kwriteconfig6 --file kwinrulesrc --group {rule_num} --key skippagerrule 2',
            ]
            
            for cmd in commands:
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
                if result.returncode != 0:
                    raise Exception(f"Command failed: {cmd}")
            
            # Update the count if new rule
            if is_new:
                subprocess.run(
                    f'kwriteconfig6 --file kwinrulesrc --group General --key count {rule_num}',
                    shell=True,
                    capture_output=True,
                    timeout=5
                )
            
            # Reload KWin configuration
            self._reload_kwin()
            
            # Update status
            self._update_rules_status()
            
            # Show success message
            action = "created" if is_new else "updated"
            QMessageBox.information(
                self,
                "Success",
                f"Window rules {action} successfully!\n\n"
                "The floating window will now stay on top. "
                "You may need to close and reopen the floating window for changes to take effect."
            )
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"Failed to create window rules:\n{str(e)}\n\n"
                "Make sure kwriteconfig6 and qdbus6 are installed."
            )
    
    def _find_timetasktray_rule(self):
        """Find the rule number for TimeTaskTray if it exists"""
        try:
            result = subprocess.run(
                'kreadconfig6 --file kwinrulesrc --group General --key count',
                shell=True,
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode != 0:
                return None
            
            count = int(result.stdout.strip() or '0')
            
            # Check each rule
            for i in range(1, count + 1):
                result = subprocess.run(
                    f'kreadconfig6 --file kwinrulesrc --group {i} --key Description',
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                if 'TimeTaskTray' in result.stdout:
                    return i
            
            return None
            
        except Exception:
            return None
    
    def _get_next_kde_rule_number(self) -> int:
        """Get the next available rule number"""
        try:
            result = subprocess.run(
                'kreadconfig6 --file kwinrulesrc --group General --key count',
                shell=True,
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0 and result.stdout.strip():
                return int(result.stdout.strip()) + 1
            
            return 1
            
        except Exception:
            return 1
    
    def _reload_kwin(self):
        """Reload KWin configuration"""
        try:
            # Try KDE 6 method first
            result = subprocess.run(
                'qdbus6 org.kde.KWin /KWin reconfigure',
                shell=True,
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode != 0:
                # Fallback to KDE 5 method
                subprocess.run(
                    'qdbus org.kde.KWin /KWin reconfigure',
                    shell=True,
                    capture_output=True,
                    timeout=5
                )
            
        except Exception:
            pass
            if result.returncode != 0:
                # Fallback to KDE 5 method
                subprocess.run(
                    'qdbus org.kde.KWin /KWin reconfigure',
                    shell=True,
                    capture_output=True,
                    timeout=5
                )
            
        except Exception:
            pass
