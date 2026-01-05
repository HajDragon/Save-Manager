"""
Backup Scheduler for automatic scheduled backups.
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Optional, Callable
import schedule

from utils.logger import get_logger

logger = get_logger(__name__)


class BackupScheduler:
    """Handles automatic backup scheduling."""
    
    def __init__(self, backup_callback: Callable[[], None]):
        """
        Initialize scheduler.
        
        Args:
            backup_callback: Function to call when backup is due
        """
        self.backup_callback = backup_callback
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._schedule = schedule.Scheduler()
        self._current_job = None
    
    def start(self) -> None:
        """Start the scheduler thread."""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self._thread.start()
        logger.info("Backup scheduler started")
    
    def stop(self) -> None:
        """Stop the scheduler thread."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None
        self._schedule.clear()
        logger.info("Backup scheduler stopped")
    
    def _run_scheduler(self) -> None:
        """Main scheduler loop."""
        while self._running:
            self._schedule.run_pending()
            time.sleep(1)
    
    def _execute_backup(self) -> None:
        """Execute backup with error handling."""
        try:
            logger.info("Scheduled backup triggered")
            self.backup_callback()
        except Exception as e:
            logger.error(f"Scheduled backup failed: {e}")
    
    def set_schedule(
        self,
        interval: str = "daily",
        time_str: str = "02:00",
        enabled: bool = True
    ) -> None:
        """
        Configure backup schedule.
        
        Args:
            interval: 'hourly', 'daily', 'weekly'
            time_str: Time in HH:MM format (for daily/weekly)
            enabled: Whether scheduling is enabled
        """
        # Clear existing jobs
        self._schedule.clear()
        self._current_job = None
        
        if not enabled:
            logger.info("Backup scheduling disabled")
            return
        
        try:
            if interval == "hourly":
                self._current_job = self._schedule.every().hour.do(self._execute_backup)
                logger.info("Scheduled hourly backups")
                
            elif interval == "daily":
                self._current_job = self._schedule.every().day.at(time_str).do(self._execute_backup)
                logger.info(f"Scheduled daily backups at {time_str}")
                
            elif interval == "weekly":
                self._current_job = self._schedule.every().monday.at(time_str).do(self._execute_backup)
                logger.info(f"Scheduled weekly backups on Monday at {time_str}")
                
            else:
                logger.warning(f"Unknown interval: {interval}")
                return
            
        except Exception as e:
            logger.error(f"Failed to set schedule: {e}")
    
    def get_next_run(self) -> Optional[datetime]:
        """Get the next scheduled run time."""
        if self._current_job and self._current_job.next_run:
            return self._current_job.next_run
        return None
    
    def get_next_run_str(self) -> str:
        """Get next run time as formatted string."""
        next_run = self.get_next_run()
        if next_run:
            return next_run.strftime("%Y-%m-%d %H:%M:%S")
        return "Not scheduled"
    
    def run_now(self) -> None:
        """Trigger a backup immediately."""
        threading.Thread(target=self._execute_backup, daemon=True).start()
    
    @property
    def is_running(self) -> bool:
        """Check if scheduler is running."""
        return self._running
    
    @property
    def has_pending_jobs(self) -> bool:
        """Check if there are pending jobs."""
        return len(self._schedule.jobs) > 0
