"""
Configuration management for TimeTaskTray
Handles loading, saving, and validating configuration in TOML format
"""
import os
import tomli
import tomli_w
from pathlib import Path
from typing import Dict, Any
from dataclasses import dataclass, asdict


@dataclass
class DisplayConfig:
    """Display configuration options"""
    show_elapsed_time: bool = True
    show_tags: bool = True
    show_task_name: bool = True
    show_icon_only: bool = False


@dataclass
class WindowConfig:
    """Floating window configuration"""
    position: str = "top"  # top, bottom, float
    width: int = 400
    height: int = 100
    always_on_top: bool = True
    auto_hide_delay: int = 0  # 0 = no auto-hide


@dataclass
class ShortcutConfig:
    """Global shortcut configuration"""
    toggle_window: str = "<Super>t"
    start_task: str = ""
    stop_task: str = ""


@dataclass
class AppConfig:
    """Main application configuration"""
    display: DisplayConfig
    window: WindowConfig
    shortcuts: ShortcutConfig
    taskwarrior_path: str = "task"
    timewarrior_path: str = "timew"
    update_interval: int = 1000  # milliseconds
    first_run_complete: bool = False


class ConfigManager:
    """Manages application configuration"""
    
    def __init__(self):
        self.config_dir = self._get_config_dir()
        self.config_file = self.config_dir / "config.toml"
        self.config_dir.mkdir(parents=True, exist_ok=True)
    
    @staticmethod
    def _get_config_dir() -> Path:
        """Get XDG_CONFIG_HOME directory"""
        xdg_config = os.environ.get('XDG_CONFIG_HOME')
        if xdg_config:
            base_dir = Path(xdg_config)
        else:
            base_dir = Path.home() / '.config'
        return base_dir / 'timetasktray'
    
    def config_exists(self) -> bool:
        """Check if configuration file exists"""
        return self.config_file.exists()
    
    def load_config(self) -> AppConfig:
        """Load configuration from file or return defaults"""
        if not self.config_exists():
            return self._get_default_config()
        
        try:
            with open(self.config_file, 'rb') as f:
                data = tomli.load(f)
            return self._dict_to_config(data)
        except Exception as e:
            print(f"Error loading config: {e}, using defaults")
            return self._get_default_config()
    
    def save_config(self, config: AppConfig) -> bool:
        """Save configuration to file"""
        try:
            data = self._config_to_dict(config)
            with open(self.config_file, 'wb') as f:
                tomli_w.dump(data, f)
            return True
        except Exception as e:
            print(f"Error saving config: {e}")
            return False
    
    @staticmethod
    def _get_default_config() -> AppConfig:
        """Get default configuration"""
        return AppConfig(
            display=DisplayConfig(),
            window=WindowConfig(),
            shortcuts=ShortcutConfig()
        )
    
    @staticmethod
    def _config_to_dict(config: AppConfig) -> Dict[str, Any]:
        """Convert config object to dictionary"""
        return {
            'display': asdict(config.display),
            'window': asdict(config.window),
            'shortcuts': asdict(config.shortcuts),
            'taskwarrior_path': config.taskwarrior_path,
            'timewarrior_path': config.timewarrior_path,
            'update_interval': config.update_interval,
            'first_run_complete': config.first_run_complete
        }
    
    @staticmethod
    def _dict_to_config(data: Dict[str, Any]) -> AppConfig:
        """Convert dictionary to config object"""
        return AppConfig(
            display=DisplayConfig(**data.get('display', {})),
            window=WindowConfig(**data.get('window', {})),
            shortcuts=ShortcutConfig(**data.get('shortcuts', {})),
            taskwarrior_path=data.get('taskwarrior_path', 'task'),
            timewarrior_path=data.get('timewarrior_path', 'timew'),
            update_interval=data.get('update_interval', 1000),
            first_run_complete=data.get('first_run_complete', False)
        )
