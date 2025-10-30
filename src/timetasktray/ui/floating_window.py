"""
Floating window with task and time tracking information
"""
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPalette, QColor
from datetime import timedelta
from typing import Optional
import logging
import subprocess
import os


class FloatingWindow(QWidget):
    """Floating window for displaying task status"""
    
    def __init__(self, task_manager, time_manager, config_manager):
        super().__init__()
        
        self.task_manager = task_manager
        self.time_manager = time_manager
        self.config_manager = config_manager
        self.config = config_manager.load_config()
        self.logger = logging.getLogger(__name__)
        
        # Set window title for window manager rules
        self.setWindowTitle("TimeTaskTray")
        
        # Setup KDE window rules on first run
        self.setup_kde_window_rules()
        
        self.setup_window()
        self.setup_ui()
        self.setup_global_shortcut()
    
    def setup_window(self):
        """Setup window properties"""
        # Window flags - combine multiple flags properly
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.config.window.always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        
        self.setWindowFlags(flags)
        
        # Additional attributes (these may not work on Wayland but don't hurt)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, False)
        self.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeUtility, True)
        
        # Set window class for easier window manager identification
        # This helps with KDE window rules
        try:
            from PySide6.QtGui import QGuiApplication
            app = QGuiApplication.instance()
            if app:
                app.setDesktopFileName("timetasktray")
        except:
            pass
        
        # Fixed size
        self.setFixedSize(self.config.window.width, self.config.window.height)
        
        # Apply theme based on system
        self.apply_theme()
        
        # Position window
        self.position_window()
        
        # Initially hidden
        self.hide()
    
    def apply_theme(self):
        """Apply theme based on system color scheme"""
        palette = self.palette()
        
        # Check if system is in dark mode
        bg_color = palette.color(QPalette.ColorRole.Window)
        is_dark = bg_color.lightness() < 128
        
        if is_dark:
            # Dark theme
            self.setStyleSheet("""
                QWidget {
                    background-color: #2b2b2b;
                    color: #ffffff;
                    font-size: 12px;
                    border: 1px solid #555555;
                }
                QLabel {
                    padding: 5px;
                }
            """)
        else:
            # Light theme
            self.setStyleSheet("""
                QWidget {
                    background-color: #f0f0f0;
                    color: #000000;
                    font-size: 12px;
                    border: 1px solid #cccccc;
                }
                QLabel {
                    padding: 5px;
                }
            """)
    
    def position_window(self):
        """Position window based on configuration"""
        from PySide6.QtGui import QGuiApplication
        
        screen = QGuiApplication.primaryScreen().geometry()
        window_rect = self.geometry()
        
        if self.config.window.position == "top":
            # Center horizontally, attach to top
            x = (screen.width() - window_rect.width()) // 2
            y = 0
        elif self.config.window.position == "bottom":
            # Center horizontally, attach to bottom
            x = (screen.width() - window_rect.width()) // 2
            y = screen.height() - window_rect.height()
        else:  # float
            # Center on screen
            x = (screen.width() - window_rect.width()) // 2
            y = (screen.height() - window_rect.height()) // 2
        
        self.move(x, y)
    
    def setup_ui(self):
        """Setup UI elements"""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(5)
        
        # Status label
        self.status_label = QLabel("Not tracking")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)
        
        # Task label
        self.task_label = QLabel("")
        self.task_label.setWordWrap(True)
        layout.addWidget(self.task_label)
        
        # Time label
        self.time_label = QLabel("")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.time_label)
        
        # Tags label
        self.tags_label = QLabel("")
        self.tags_label.setWordWrap(True)
        layout.addWidget(self.tags_label)
        
        self.setLayout(layout)
    
    def setup_global_shortcut(self):
        """Setup global shortcut for toggling window"""
        # Note: Global shortcuts on Linux require platform-specific solutions
        # This is a placeholder for the actual implementation
        # Real implementation would use libraries like python-xlib or keybinder
        pass
    
    def setup_kde_window_rules(self):
        """Setup KDE window rules for always-on-top behavior on Wayland"""
        # Check if running on KDE Wayland
        if not self._is_kde_wayland():
            return
        
        # Check if rule already exists
        if self._kde_rule_exists():
            self.logger.debug("KDE window rule already exists")
            return
        
        try:
            self.logger.info("Creating KDE window rule for TimeTaskTray")
            
            # Find the next available rule number
            rule_num = self._get_next_kde_rule_number()
            
            # Create the rule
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
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                if result.returncode != 0:
                    self.logger.warning(f"Failed to run: {cmd}")
            
            # Update the count of rules
            subprocess.run(
                f'kwriteconfig6 --file kwinrulesrc --group General --key count {rule_num}',
                shell=True,
                capture_output=True
            )
            
            # Reload KWin configuration
            self._reload_kwin()
            
            self.logger.info("KDE window rule created successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to create KDE window rule: {e}")
    
    def _is_kde_wayland(self) -> bool:
        """Check if running on KDE Plasma with Wayland"""
        desktop = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
        session_type = os.environ.get('XDG_SESSION_TYPE', '').lower()
        
        is_kde = 'kde' in desktop or 'plasma' in desktop
        is_wayland = session_type == 'wayland'
        
        return is_kde and is_wayland
    
    def _kde_rule_exists(self) -> bool:
        """Check if a KDE rule for TimeTaskTray already exists"""
        try:
            result = subprocess.run(
                'kreadconfig6 --file kwinrulesrc --group General --key count',
                shell=True,
                capture_output=True,
                text=True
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
                    text=True
                )
                
                if 'TimeTaskTray' in result.stdout:
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking for existing KDE rule: {e}")
            return False
    
    def _get_next_kde_rule_number(self) -> int:
        """Get the next available rule number"""
        try:
            result = subprocess.run(
                'kreadconfig6 --file kwinrulesrc --group General --key count',
                shell=True,
                capture_output=True,
                text=True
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
            
            self.logger.info("KWin configuration reloaded")
            
        except Exception as e:
            self.logger.warning(f"Failed to reload KWin: {e}")
    
    def update_status(self, is_tracking: bool, current_task, elapsed_time: Optional[timedelta]):
        """Update window content based on current status"""
        if not self.isVisible():
            return
        
        if is_tracking and current_task:
            self.status_label.setText("⏱️ Tracking")
            
            if self.config.display.show_task_name:
                self.task_label.setText(f"Task: {current_task.description}")
                self.task_label.show()
            else:
                self.task_label.hide()
            
            if self.config.display.show_elapsed_time and elapsed_time:
                formatted_time = self.time_manager.format_elapsed_time(elapsed_time)
                self.time_label.setText(f"Time: {formatted_time}")
                self.time_label.show()
            else:
                self.time_label.hide()
            
            if self.config.display.show_tags and current_task.tags:
                self.tags_label.setText(f"Tags: {', '.join(current_task.tags)}")
                self.tags_label.show()
            else:
                self.tags_label.hide()
        else:
            self.status_label.setText("⏸️ Not tracking")
            self.task_label.hide()
            self.time_label.hide()
            self.tags_label.hide()
    
    def toggle_visibility(self):
        """Toggle window visibility"""
        if self.isVisible():
            self.hide()
        else:
            self.show()
            # Ensure window is raised and activated
            self.raise_()
            self.activateWindow()
            # Force window to stay on top (workaround for some window managers)
            if self.config.window.always_on_top:
                flags = self.windowFlags()
                self.setWindowFlags(flags | Qt.WindowType.WindowStaysOnTopHint)
                self.show()  # Need to show again after changing flags
    
    def mousePressEvent(self, event):
        """Handle mouse press for window dragging (if floating)"""
        if self.config.window.position == "float":
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
    
    def mouseMoveEvent(self, event):
        """Handle mouse move for window dragging (if floating)"""
        if self.config.window.position == "float" and hasattr(self, 'drag_position'):
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()
