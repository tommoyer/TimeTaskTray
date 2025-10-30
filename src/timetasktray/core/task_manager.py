"""
Task management interface for Taskwarrior
Handles all interactions with the task CLI
"""
import subprocess
import json
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class Task:
    """Represents a task from Taskwarrior"""
    id: str
    uuid: str
    description: str
    status: str
    tags: List[str]
    annotations: List[str]
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Task':
        """Create Task from dictionary"""
        return cls(
            id=str(data.get('id', '')),
            uuid=data.get('uuid', ''),
            description=data.get('description', ''),
            status=data.get('status', ''),
            tags=data.get('tags', []),
            annotations=[a.get('description', '') for a in data.get('annotations', [])]
        )


class TaskManager:
    """Manages interaction with Taskwarrior"""
    
    def __init__(self, config):
        self.config = config
        self.task_cmd = config.taskwarrior_path
        self.logger = logging.getLogger(__name__)
    
    def _run_command(self, args: List[str]) -> subprocess.CompletedProcess:
        """Run taskwarrior command"""
        cmd = [self.task_cmd] + args
        self.logger.debug(f"Running command: {' '.join(cmd)}")
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False
        )
    
    def get_active_task(self) -> Optional[Task]:
        """Get currently active task"""
        result = self._run_command(['rc.verbose=nothing', '+ACTIVE', 'export'])
        if result.returncode != 0 or not result.stdout.strip():
            return None
        
        try:
            tasks = json.loads(result.stdout)
            if tasks:
                return Task.from_dict(tasks[0])
        except json.JSONDecodeError as e:
            self.logger.error(f"Error parsing task JSON: {e}")
        
        return None
    
    def get_pending_tasks(self) -> List[Task]:
        """Get all pending tasks"""
        result = self._run_command(['rc.verbose=nothing', 'status:pending', 'export'])
        if result.returncode != 0:
            return []
        
        try:
            tasks_data = json.loads(result.stdout)
            return [Task.from_dict(t) for t in tasks_data]
        except json.JSONDecodeError as e:
            self.logger.error(f"Error parsing tasks JSON: {e}")
            return []
    
    def start_task(self, task_id: str) -> bool:
        """Start working on a task"""
        result = self._run_command([task_id, 'start'])
        success = result.returncode == 0
        if success:
            self.logger.info(f"Started task {task_id}")
        else:
            self.logger.error(f"Failed to start task {task_id}: {result.stderr}")
        return success
    
    def stop_task(self, task_id: str) -> bool:
        """Stop working on a task"""
        result = self._run_command([task_id, 'stop'])
        success = result.returncode == 0
        if success:
            self.logger.info(f"Stopped task {task_id}")
        else:
            self.logger.error(f"Failed to stop task {task_id}: {result.stderr}")
        return success
    
    def complete_task(self, task_id: str) -> bool:
        """Mark task as complete"""
        result = self._run_command([task_id, 'done'])
        success = result.returncode == 0
        if success:
            self.logger.info(f"Completed task {task_id}")
        else:
            self.logger.error(f"Failed to complete task {task_id}: {result.stderr}")
        return success
    
    def add_task(self, description: str, tags: List[str] = None) -> Optional[str]:
        """Add a new task"""
        args = ['add', description]
        if tags:
            args.extend([f'+{tag}' for tag in tags])
        
        result = self._run_command(args)
        if result.returncode == 0:
            # Extract task ID from output
            output = result.stdout
            # Output format: "Created task 123."
            if 'Created task' in output:
                task_id = output.split('Created task')[1].split('.')[0].strip()
                self.logger.info(f"Added task {task_id}")
                return task_id
        else:
            self.logger.error(f"Failed to add task: {result.stderr}")
        
        return None
    
    def annotate_task(self, task_id: str, annotation: str) -> bool:
        """Add annotation to task"""
        result = self._run_command([task_id, 'annotate', annotation])
        success = result.returncode == 0
        if success:
            self.logger.info(f"Annotated task {task_id}")
        else:
            self.logger.error(f"Failed to annotate task {task_id}: {result.stderr}")
        return success
    
    def modify_tags(self, task_id: str, add_tags: List[str] = None, 
                   remove_tags: List[str] = None) -> bool:
        """Modify task tags"""
        args = [task_id, 'modify']
        
        if add_tags:
            args.extend([f'+{tag}' for tag in add_tags])
        if remove_tags:
            args.extend([f'-{tag}' for tag in remove_tags])
        
        result = self._run_command(args)
        success = result.returncode == 0
        if success:
            self.logger.info(f"Modified tags for task {task_id}")
        else:
            self.logger.error(f"Failed to modify tags for task {task_id}: {result.stderr}")
        return success
