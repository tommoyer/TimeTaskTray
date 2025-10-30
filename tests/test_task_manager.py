"""
Tests for TaskManager
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import subprocess
import json
from timetasktray.core.task_manager import TaskManager, Task
from timetasktray.config import AppConfig


@pytest.fixture
def config():
    """Create a mock config"""
    config = Mock(spec=AppConfig)
    config.taskwarrior_path = 'task'
    return config


@pytest.fixture
def task_manager(config):
    """Create a TaskManager instance"""
    return TaskManager(config)


def test_task_from_dict():
    """Test creating Task from dictionary"""
    data = {
        'id': 1,
        'uuid': 'abc-123',
        'description': 'Test task',
        'status': 'pending',
        'tags': ['work', 'urgent'],
        'annotations': [
            {'description': 'First note'},
            {'description': 'Second note'}
        ]
    }
    
    task = Task.from_dict(data)
    
    assert task.id == '1'
    assert task.uuid == 'abc-123'
    assert task.description == 'Test task'
    assert task.status == 'pending'
    assert task.tags == ['work', 'urgent']
    assert task.annotations == ['First note', 'Second note']


@patch('subprocess.run')
def test_get_active_task(mock_run, task_manager):
    """Test getting active task"""
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = json.dumps([{
        'id': 1,
        'uuid': 'test-uuid',
        'description': 'Active task',
        'status': 'pending',
        'tags': ['test']
    }])
    mock_run.return_value = mock_result
    
    task = task_manager.get_active_task()
    
    assert task is not None
    assert task.description == 'Active task'
    assert task.tags == ['test']
    mock_run.assert_called_once()


@patch('subprocess.run')
def test_get_active_task_none(mock_run, task_manager):
    """Test getting active task when none exists"""
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = ''
    mock_run.return_value = mock_result
    
    task = task_manager.get_active_task()
    
    assert task is None


@patch('subprocess.run')
def test_get_pending_tasks(mock_run, task_manager):
    """Test getting pending tasks"""
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = json.dumps([
        {'id': 1, 'uuid': 'uuid-1', 'description': 'Task 1', 'status': 'pending'},
        {'id': 2, 'uuid': 'uuid-2', 'description': 'Task 2', 'status': 'pending'}
    ])
    mock_run.return_value = mock_result
    
    tasks = task_manager.get_pending_tasks()
    
    assert len(tasks) == 2
    assert tasks[0].description == 'Task 1'
    assert tasks[1].description == 'Task 2'


@patch('subprocess.run')
def test_start_task(mock_run, task_manager):
    """Test starting a task"""
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_run.return_value = mock_result
    
    result = task_manager.start_task('1')
    
    assert result is True
    mock_run.assert_called_once()
    args = mock_run.call_args[0][0]
    assert '1' in args
    assert 'start' in args


@patch('subprocess.run')
def test_stop_task(mock_run, task_manager):
    """Test stopping a task"""
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_run.return_value = mock_result
    
    result = task_manager.stop_task('1')
    
    assert result is True
    args = mock_run.call_args[0][0]
    assert '1' in args
    assert 'stop' in args


@patch('subprocess.run')
def test_complete_task(mock_run, task_manager):
    """Test completing a task"""
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_run.return_value = mock_result
    
    result = task_manager.complete_task('1')
    
    assert result is True
    args = mock_run.call_args[0][0]
    assert '1' in args
    assert 'done' in args


@patch('subprocess.run')
def test_add_task(mock_run, task_manager):
    """Test adding a new task"""
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = 'Created task 123.'
    mock_run.return_value = mock_result
    
    task_id = task_manager.add_task('New task', ['tag1', 'tag2'])
    
    assert task_id == '123'
    args = mock_run.call_args[0][0]
    assert 'add' in args
    assert 'New task' in args
    assert '+tag1' in args
    assert '+tag2' in args


@patch('subprocess.run')
def test_annotate_task(mock_run, task_manager):
    """Test annotating a task"""
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_run.return_value = mock_result
    
    result = task_manager.annotate_task('1', 'Test annotation')
    
    assert result is True
    args = mock_run.call_args[0][0]
    assert '1' in args
    assert 'annotate' in args
    assert 'Test annotation' in args


@patch('subprocess.run')
def test_modify_tags(mock_run, task_manager):
    """Test modifying task tags"""
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_run.return_value = mock_result
    
    result = task_manager.modify_tags('1', add_tags=['new'], remove_tags=['old'])
    
    assert result is True
    args = mock_run.call_args[0][0]
    assert '1' in args
    assert 'modify' in args
    assert '+new' in args
    assert '-old' in args
