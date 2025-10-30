"""
TimeTaskTray - Main entry point
"""
import logging
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

# Add src to path for development
src_path = Path(__file__).parent.parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from timetasktray.config import ConfigManager
from timetasktray.core.task_manager import TaskManager
from timetasktray.core.time_manager import TimeManager
from timetasktray.ui.first_run_wizard import FirstRunWizard
from timetasktray.ui.floating_window import FloatingWindow
from timetasktray.ui.system_tray import SystemTrayIcon
from timetasktray.utils.logger import setup_logging


class TimeTaskTrayApp:
    """Main application class for TimeTaskTray"""
    
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("TimeTaskTray")
        self.app.setOrganizationName("TimeTaskTray")
        self.app.setQuitOnLastWindowClosed(False)
        
        # Setup logging
        self.logger = setup_logging()
        self.logger.info("Starting TimeTaskTray application")
        
        # Initialize configuration
        self.config_manager = ConfigManager()
        
        # Check if first run
        if not self.config_manager.config_exists():
            self.logger.info("First run detected, showing wizard")
            self.show_first_run_wizard()
        
        # Load configuration
        self.config = self.config_manager.load_config()
        
        # Initialize managers
        self.task_manager = TaskManager(self.config)
        self.time_manager = TimeManager(self.config)
        
        # Initialize UI components
        self.system_tray = SystemTrayIcon(
            self.task_manager,
            self.time_manager,
            self.config_manager
        )
        
        self.floating_window = FloatingWindow(
            self.task_manager,
            self.time_manager,
            self.config_manager
        )
        
        # Setup connections
        self.setup_connections()
        
        # Setup update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(self.config.update_interval)
        
        # Show system tray
        self.system_tray.show()
        
        self.logger.info("TimeTaskTray initialized successfully")
    
    def show_first_run_wizard(self):
        """Show the first run wizard"""
        wizard = FirstRunWizard(self.config_manager)
        wizard.exec()
    
    def setup_connections(self):
        """Setup signal/slot connections between components"""
        # Connect system tray to floating window
        self.system_tray.toggle_floating_window.connect(
            self.floating_window.toggle_visibility
        )
        
        # Connect task/time updates
        self.system_tray.task_started.connect(self.on_task_started)
        self.system_tray.task_stopped.connect(self.on_task_stopped)
        self.system_tray.task_completed.connect(self.on_task_completed)
    
    def update_status(self):
        """Update application status periodically"""
        try:
            # Update tracking status
            is_tracking = self.time_manager.is_tracking()
            self.logger.debug(f"Tracking status: {is_tracking}")
            current_task = self.task_manager.get_active_task()
            elapsed_time = self.time_manager.get_elapsed_time()
            
            # Update UI components
            self.system_tray.update_status(is_tracking, current_task, elapsed_time)
            self.floating_window.update_status(is_tracking, current_task, elapsed_time)
        except Exception as e:
            self.logger.error(f"Error updating status: {e}", exc_info=True)
    
    def on_task_started(self, task_id: str):
        """Handle task started event"""
        self.logger.info(f"Task started: {task_id}")
        self.update_status()
    
    def on_task_stopped(self):
        """Handle task stopped event"""
        self.logger.info("Task stopped")
        self.update_status()
    
    def on_task_completed(self, task_id: str):
        """Handle task completed event"""
        self.logger.info(f"Task completed: {task_id}")
        self.update_status()
    
    def run(self):
        """Run the application"""
        return self.app.exec()


def main():
    """Main entry point"""
    try:
        app = TimeTaskTrayApp()
        sys.exit(app.run())
    except Exception as e:
        logging.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
    main()
