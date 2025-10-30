"""
Time tracking interface for Timewarrior
Handles all interactions with the timew CLI
"""
import json
import logging
import subprocess
from datetime import datetime, timedelta
from typing import List, Optional


class TimeManager:
    """Manages interaction with Timewarrior"""
    
    def __init__(self, config):
        self.config = config
        self.timew_cmd = config.timewarrior_path
        self.logger = logging.getLogger(__name__)
    
    def _run_command(self, args: List[str]) -> subprocess.CompletedProcess:
        """Run timewarrior command"""
        cmd = [self.timew_cmd] + args
        self.logger.debug(f"Running command: {' '.join(cmd)}")
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False
        )
    
    def is_tracking(self) -> bool:
        """Check if currently tracking time"""
        result = self._run_command(['get', 'dom.active'])
        if result.returncode == 0:
            # dom.active returns "1" if tracking, "0" or empty if not
            output = result.stdout.strip()
            self.logger.debug(f"dom.active output: {output}")
            return output == "1"
        return False
    
    def get_elapsed_time(self) -> Optional[timedelta]:
        """Get elapsed time for current tracking"""
        if not self.is_tracking():
            return None
        
        result = self._run_command(['export'])
        if result.returncode != 0:
            return None
        
        try:
            data = json.loads(result.stdout)
            if data and len(data) > 0:
                current = data[-1]  # Most recent entry
                if 'end' not in current:  # Currently tracking
                    start_str = current.get('start', '')
                    start_time = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
                    now = datetime.now(start_time.tzinfo)
                    return now - start_time
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            self.logger.error(f"Error getting elapsed time: {e}")
        
        return None
    
    def get_current_tags(self) -> List[str]:
        """Get tags for current tracking"""
        if not self.is_tracking():
            return []
        
        result = self._run_command(['export'])
        if result.returncode != 0:
            return []
        
        try:
            data = json.loads(result.stdout)
            if data and len(data) > 0:
                current = data[-1]
                if 'end' not in current:  # Currently tracking
                    return current.get('tags', [])
        except (json.JSONDecodeError, KeyError) as e:
            self.logger.error(f"Error getting current tags: {e}")
        
        return []
    
    def start_tracking(self, tags: List[str] = None) -> bool:
        """Start time tracking"""
        args = ['start']
        if tags:
            args.extend(tags)
        
        result = self._run_command(args)
        success = result.returncode == 0
        if success:
            self.logger.info(f"Started tracking with tags: {tags}")
        else:
            self.logger.error(f"Failed to start tracking: {result.stderr}")
        return success
    
    def stop_tracking(self) -> bool:
        """Stop time tracking"""
        if not self.is_tracking():
            self.logger.warning("Attempted to stop tracking when not tracking")
            return True
        
        result = self._run_command(['stop'])
        success = result.returncode == 0
        if success:
            self.logger.info("Stopped tracking")
        else:
            self.logger.error(f"Failed to stop tracking: {result.stderr}")
        return success
    
    def tag_current(self, tags: List[str]) -> bool:
        """Add tags to current tracking"""
        if not self.is_tracking():
            return False
        
        args = ['tag', '@1'] + tags
        result = self._run_command(args)
        success = result.returncode == 0
        if success:
            self.logger.info(f"Tagged current tracking: {tags}")
        else:
            self.logger.error(f"Failed to tag current tracking: {result.stderr}")
        return success
    
    def untag_current(self, tags: List[str]) -> bool:
        """Remove tags from current tracking"""
        if not self.is_tracking():
            return False
        
        args = ['untag', '@1'] + tags
        result = self._run_command(args)
        success = result.returncode == 0
        if success:
            self.logger.info(f"Untagged current tracking: {tags}")
        else:
            self.logger.error(f"Failed to untag current tracking: {result.stderr}")
        return success
    
    def format_elapsed_time(self, elapsed: Optional[timedelta]) -> str:
        """Format elapsed time as HH:MM:SS"""
        if elapsed is None:
            return "00:00:00"
        
        total_seconds = int(elapsed.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
