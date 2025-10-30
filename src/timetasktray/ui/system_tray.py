"""
System tray icon with menu and status indicators
"""
from PySide6.QtWidgets import QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor
from PySide6.QtCore import Signal, QObject
from datetime import timedelta
from typing import Optional
import logging


class SystemTrayIcon(QSystemTrayIcon):
    """System tray icon for TimeTaskTray"""
    
    # Signals
    toggle_floating_window = Signal()
    task_started = Signal(str)
    task_stopped = Signal()
    task_completed = Signal(str)
    
    def __init__(self, task_manager, time_manager, config_manager):
        super().__init__()
        
        self.task_manager = task_manager
        self.time_manager = time_manager
        self.config_manager = config_manager
        self.config = config_manager.load_config()
        self.logger = logging.getLogger(__name__)
        
        # Cache for status to avoid unnecessary menu rebuilds
        self._cached_status = (False, None, None)
        self._menu_open = False
        
        # Initialize icon
        self.update_icon(False)
        
        # Setup initial menu
        self.setup_menu()
        
        # Connect signals
        self.activated.connect(self.on_activated)
        
        # Connect to context menu about to show/hide signals
        if self.contextMenu():
            self.contextMenu().aboutToShow.connect(self.on_menu_about_to_show)
            self.contextMenu().aboutToHide.connect(self.on_menu_about_to_hide)
    
    def create_status_icon(self, is_tracking: bool) -> QIcon:
        """Create a colored dot icon to indicate tracking status"""
        size = 64
        pixmap = QPixmap(size, size)
        pixmap.fill(QColor(0, 0, 0, 0))  # Transparent background
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw circle
        color = QColor(0, 255, 0) if is_tracking else QColor(255, 0, 0)
        painter.setBrush(color)
        painter.setPen(QColor(0, 0, 0))
        
        margin = 8
        painter.drawEllipse(margin, margin, size - 2*margin, size - 2*margin)
        painter.end()
        
        return QIcon(pixmap)
    
    def update_icon(self, is_tracking: bool):
        """Update tray icon based on tracking status"""
        icon = self.create_status_icon(is_tracking)
        self.setIcon(icon)
    
    def on_menu_about_to_show(self):
        """Handle menu about to show"""
        self._menu_open = True
        self.logger.debug("Menu opened")
    
    def on_menu_about_to_hide(self):
        """Handle menu about to hide"""
        self._menu_open = False
        self.logger.debug("Menu closed")
    
    def update_status(self, is_tracking: bool, current_task, elapsed_time: Optional[timedelta]):
        """Update tray icon and tooltip based on current status"""
        self.update_icon(is_tracking)
        
        # Build tooltip text
        tooltip_parts = []
        
        if is_tracking and current_task:
            if self.config.display.show_task_name:
                tooltip_parts.append(f"Task: {current_task.description}")
            
            if self.config.display.show_elapsed_time and elapsed_time:
                formatted_time = self.time_manager.format_elapsed_time(elapsed_time)
                tooltip_parts.append(f"Time: {formatted_time}")
            
            if self.config.display.show_tags and current_task.tags:
                tooltip_parts.append(f"Tags: {', '.join(current_task.tags)}")
        else:
            tooltip_parts.append("Not tracking")
        
        if self.config.display.show_icon_only:
            tooltip = "TimeTaskTray"
        else:
            tooltip = "\n".join(tooltip_parts) if tooltip_parts else "TimeTaskTray"
        
        self.setToolTip(tooltip)
        
        # Store current status for menu creation
        self._cached_status = (is_tracking, current_task, elapsed_time)
        
        # Only rebuild menu if it's not currently open
        if not self._menu_open:
            self.setup_menu()
    
    def setup_menu(self):
        """Setup context menu"""
        menu = QMenu()
        
        # Get current state from cache or fresh
        if hasattr(self, '_cached_status'):
            is_tracking, current_task, elapsed_time = self._cached_status
        else:
            is_tracking = self.time_manager.is_tracking()
            current_task = self.task_manager.get_active_task()
            elapsed_time = self.time_manager.get_elapsed_time()
        
        # Status section
        if current_task:
            status_text = f"Current: {current_task.description}"
            status_action = menu.addAction(status_text)
            status_action.setEnabled(False)
            
            if elapsed_time:
                time_text = f"Elapsed: {self.time_manager.format_elapsed_time(elapsed_time)}"
                time_action = menu.addAction(time_text)
                time_action.setEnabled(False)
            
            menu.addSeparator()
        
        # Action menu items
        if is_tracking and current_task:
            # Stop tracking action
            stop_action = menu.addAction("Stop Task")
            stop_action.triggered.connect(self.on_stop_task)
            
            # Complete task action
            complete_action = menu.addAction("Complete Task")
            complete_action.triggered.connect(self.on_complete_task)
            
            # Annotate action
            annotate_action = menu.addAction("Add Note...")
            annotate_action.triggered.connect(self.on_annotate_task)
        else:
            # Start existing task submenu
            start_menu = menu.addMenu("Start Existing Task")
            pending_tasks = self.task_manager.get_pending_tasks()
            
            if pending_tasks:
                for task in pending_tasks[:10]:  # Limit to 10 tasks
                    task_action = start_menu.addAction(task.description)
                    task_action.triggered.connect(
                        lambda checked=False, tid=task.id: self.on_start_existing_task(tid)
                    )
            else:
                no_tasks = start_menu.addAction("No pending tasks")
                no_tasks.setEnabled(False)
            
            # Start new task action
            new_task_action = menu.addAction("Start New Task...")
            new_task_action.triggered.connect(self.on_start_new_task)
        
        menu.addSeparator()
        
        # Toggle window action
        toggle_action = menu.addAction("Toggle Window")
        toggle_action.triggered.connect(self.toggle_floating_window.emit)
        
        # Settings action
        settings_action = menu.addAction("Settings...")
        settings_action.triggered.connect(self.on_settings)
        
        menu.addSeparator()
        
        # Quit action
        quit_action = menu.addAction("Quit")
        quit_action.triggered.connect(self.on_quit)
        
        # Disconnect old menu signals if they exist
        old_menu = self.contextMenu()
        if old_menu:
            try:
                old_menu.aboutToShow.disconnect()
                old_menu.aboutToHide.disconnect()
            except:
                pass
        
        self.setContextMenu(menu)
        
        # Connect new menu signals
        menu.aboutToShow.connect(self.on_menu_about_to_show)
        menu.aboutToHide.connect(self.on_menu_about_to_hide)
    
    def on_activated(self, reason):
        """Handle tray icon activation"""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_floating_window.emit()
    
    def on_start_existing_task(self, task_id: str):
        """Start working on existing task"""
        task = self.task_manager.get_active_task()
        if task:
            self.task_manager.stop_task(task.id)
            self.time_manager.stop_tracking()
        
        if self.task_manager.start_task(task_id):
            # Get task to get tags
            tasks = self.task_manager.get_pending_tasks()
            task = next((t for t in tasks if t.id == task_id), None)
            tags = task.tags if task else []
            
            self.time_manager.start_tracking(tags)
            self.task_started.emit(task_id)
    
    def on_start_new_task(self):
        """Start working on new task"""
        from PySide6.QtWidgets import QInputDialog
        
        description, ok = QInputDialog.getText(
            None,
            "New Task",
            "Task description:"
        )
        
        if ok and description:
            task_id = self.task_manager.add_task(description)
            if task_id:
                self.on_start_existing_task(task_id)
    
    def on_stop_task(self):
        """Stop current task"""
        task = self.task_manager.get_active_task()
        if task:
            self.task_manager.stop_task(task.id)
        self.time_manager.stop_tracking()
        self.task_stopped.emit()
    
    def on_complete_task(self):
        """Complete current task"""
        task = self.task_manager.get_active_task()
        if task:
            self.time_manager.stop_tracking()
            self.task_manager.complete_task(task.id)
            self.task_completed.emit(task.id)
    
    def on_annotate_task(self):
        """Add annotation to current task"""
        from PySide6.QtWidgets import QInputDialog
        
        task = self.task_manager.get_active_task()
        if not task:
            return
        
        annotation, ok = QInputDialog.getText(
            None,
            "Add Note",
            "Note:"
        )
        
        if ok and annotation:
            self.task_manager.annotate_task(task.id, annotation)
    
    def on_settings(self):
        """Show settings dialog"""
        from timetasktray.ui.settings_dialog import SettingsDialog
        dialog = SettingsDialog(self.config_manager)
        dialog.exec()
        self.config = self.config_manager.load_config()
    
    def on_quit(self):
        """Quit application"""
        from PySide6.QtWidgets import QApplication
        QApplication.quit()
