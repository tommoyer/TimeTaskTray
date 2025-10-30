"""
Tests for configuration management
"""
import pytest
from pathlib import Path
import tempfile
import os
from timetasktray.config import ConfigManager, AppConfig, DisplayConfig, WindowConfig, ShortcutConfig


@pytest.fixture
def temp_config_dir(monkeypatch):
    """Create a temporary config directory"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Mock XDG_CONFIG_HOME
        config_path = Path(tmpdir) / 'timetasktray'
        monkeypatch.setenv('XDG_CONFIG_HOME', tmpdir)
        yield config_path


def test_config_manager_initialization(temp_config_dir):
    """Test ConfigManager initialization"""
    manager = ConfigManager()
    assert manager.config_dir == temp_config_dir
    assert temp_config_dir.exists()


def test_config_exists(temp_config_dir):
    """Test checking if config exists"""
    manager = ConfigManager()
    assert not manager.config_exists()
    
    # Create config file
    manager.config_file.touch()
    assert manager.config_exists()


def test_default_config():
    """Test default configuration values"""
    manager = ConfigManager()
    config = manager._get_default_config()
    
    assert isinstance(config, AppConfig)
    assert config.display.show_elapsed_time is True
    assert config.display.show_tags is True
    assert config.display.show_task_name is True
    assert config.window.position == "top"
    assert config.window.always_on_top is True
    assert config.taskwarrior_path == "task"
    assert config.timewarrior_path == "timew"


def test_save_and_load_config(temp_config_dir):
    """Test saving and loading configuration"""
    manager = ConfigManager()
    
    # Create a config
    config = AppConfig(
        display=DisplayConfig(show_elapsed_time=False),
        window=WindowConfig(position="bottom", width=500),
        shortcuts=ShortcutConfig(toggle_window="<Ctrl><Alt>t")
    )
    
    # Save config
    assert manager.save_config(config)
    assert manager.config_file.exists()
    
    # Load config
    loaded_config = manager.load_config()
    assert loaded_config.display.show_elapsed_time is False
    assert loaded_config.window.position == "bottom"
    assert loaded_config.window.width == 500
    assert loaded_config.shortcuts.toggle_window == "<Ctrl><Alt>t"


def test_config_to_dict():
    """Test converting config to dictionary"""
    manager = ConfigManager()
    config = manager._get_default_config()
    
    data = manager._config_to_dict(config)
    
    assert isinstance(data, dict)
    assert 'display' in data
    assert 'window' in data
    assert 'shortcuts' in data
    assert data['taskwarrior_path'] == 'task'


def test_dict_to_config():
    """Test converting dictionary to config"""
    manager = ConfigManager()
    
    data = {
        'display': {
            'show_elapsed_time': False,
            'show_tags': True,
            'show_task_name': False,
            'show_icon_only': True
        },
        'window': {
            'position': 'float',
            'width': 600,
            'height': 150,
            'always_on_top': False,
            'auto_hide_delay': 5
        },
        'shortcuts': {
            'toggle_window': '<Super>w',
            'start_task': '',
            'stop_task': ''
        },
        'taskwarrior_path': '/usr/bin/task',
        'timewarrior_path': '/usr/bin/timew',
        'update_interval': 2000,
        'first_run_complete': True
    }
    
    config = manager._dict_to_config(data)
    
    assert config.display.show_elapsed_time is False
    assert config.display.show_icon_only is True
    assert config.window.position == 'float'
    assert config.window.width == 600
    assert config.shortcuts.toggle_window == '<Super>w'
    assert config.taskwarrior_path == '/usr/bin/task'
    assert config.update_interval == 2000
    assert config.first_run_complete is True


def test_load_config_with_missing_file(temp_config_dir):
    """Test loading config when file doesn't exist"""
    manager = ConfigManager()
    config = manager.load_config()
    
    # Should return default config
    assert isinstance(config, AppConfig)
    assert config.display.show_elapsed_time is True
