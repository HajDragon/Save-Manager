"""
Backup Manager - Orchestrates the backup process.
"""

import os
from datetime import datetime
from typing import List, Optional, Callable, Dict, Any
from dataclasses import dataclass, field
from enum import Enum
import threading
import queue

from core.file_processor import FileProcessor
from core.telegram_client import TelegramClientSync
from utils.logger import get_logger
from utils.config_manager import ConfigManager, DirectoryConfig

logger = get_logger(__name__)


class BackupStatus(Enum):
    """Backup operation status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPRESSING = "compressing"
    UPLOADING = "uploading"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class BackupResult:
    """Result of a backup operation."""
    success: bool
    status: BackupStatus
    archive_path: Optional[str] = None
    archive_size: int = 0
    file_count: int = 0
    directories: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    duration_seconds: float = 0.0


class BackupManager:
    """Manages backup operations, coordinating file processing and Telegram uploads."""
    
    def __init__(self, config_manager: ConfigManager):
        """
        Initialize BackupManager.
        
        Args:
            config_manager: Configuration manager instance
        """
        self.config = config_manager
        self.file_processor = FileProcessor(
            compression_level=self.config.get_backup_settings().get('compression_level', 6)
        )
        self._telegram_client = None
        self._is_running = False
        self._cancel_requested = False
        self._progress_queue = queue.Queue()
    
    @property
    def telegram_client(self) -> Optional[TelegramClientSync]:
        """Lazy initialization of Telegram client."""
        if self._telegram_client is None:
            telegram_config = self.config.get_telegram_config()
            if telegram_config.get('bot_token') and telegram_config.get('chat_id'):
                self._telegram_client = TelegramClientSync(
                    bot_token=telegram_config['bot_token'],
                    chat_id=telegram_config['chat_id']
                )
        return self._telegram_client
    
    def refresh_telegram_client(self) -> None:
        """Refresh Telegram client with current config."""
        self._telegram_client = None
    
    def verify_telegram_connection(self) -> bool:
        """Verify Telegram bot connection."""
        if self.telegram_client is None:
            logger.error("Telegram not configured")
            return False
        return self.telegram_client.verify_connection()
    
    def get_enabled_directories(self) -> List[DirectoryConfig]:
        """Get list of enabled directories for backup."""
        return [d for d in self.config.get_directories() if d.enabled]
    
    def calculate_backup_size(self, directories: Optional[List[DirectoryConfig]] = None) -> Dict[str, Any]:
        """
        Calculate estimated backup size.
        
        Args:
            directories: Directories to calculate (default: enabled directories)
            
        Returns:
            Dict with size information
        """
        if directories is None:
            directories = self.get_enabled_directories()
        
        total_size = 0
        total_files = 0
        dir_sizes = {}
        
        for dir_config in directories:
            if os.path.exists(dir_config.path):
                self.file_processor.set_exclude_patterns(dir_config.exclude_patterns)
                files = self.file_processor.get_files_in_directory(dir_config.path)
                size = sum(os.path.getsize(f) for f in files)
                dir_sizes[dir_config.name] = {
                    'size': size,
                    'file_count': len(files),
                    'size_formatted': FileProcessor.format_size(size)
                }
                total_size += size
                total_files += len(files)
        
        return {
            'total_size': total_size,
            'total_files': total_files,
            'total_size_formatted': FileProcessor.format_size(total_size),
            'directories': dir_sizes,
            'estimated_compressed': FileProcessor.format_size(int(total_size * 0.6))  # Rough estimate
        }
    
    def create_backup(
        self,
        directories: Optional[List[DirectoryConfig]] = None,
        archive_name: Optional[str] = None,
        progress_callback: Optional[Callable[[str, int, int, str], None]] = None
    ) -> BackupResult:
        """
        Create a backup archive from specified directories.
        
        Args:
            directories: Directories to backup (default: enabled directories)
            archive_name: Custom archive name
            progress_callback: Callback(stage, current, total, message)
            
        Returns:
            BackupResult with operation details
        """
        start_time = datetime.now()
        self._is_running = True
        self._cancel_requested = False
        
        if directories is None:
            directories = self.get_enabled_directories()
        
        if not directories:
            return BackupResult(
                success=False,
                status=BackupStatus.FAILED,
                error_message="No directories configured for backup"
            )
        
        # Generate archive name
        if archive_name is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            archive_name = f"backup_{timestamp}"
        
        try:
            # Collect all source paths
            source_paths = []
            dir_names = []
            
            for dir_config in directories:
                if self._cancel_requested:
                    return BackupResult(
                        success=False,
                        status=BackupStatus.CANCELLED,
                        error_message="Backup cancelled by user"
                    )
                
                if os.path.exists(dir_config.path):
                    source_paths.append(dir_config.path)
                    dir_names.append(dir_config.name)
                else:
                    logger.warning(f"Directory not found: {dir_config.path}")
            
            if not source_paths:
                return BackupResult(
                    success=False,
                    status=BackupStatus.FAILED,
                    error_message="No valid directories found"
                )
            
            # Update progress
            if progress_callback:
                progress_callback("compressing", 0, 100, "Creating archive...")
            
            # Create zip archive
            def compression_progress(current, total, filename):
                if progress_callback:
                    percent = int((current / total) * 100) if total > 0 else 0
                    progress_callback("compressing", percent, 100, f"Adding: {filename}")
            
            backup_settings = self.config.get_backup_settings()
            output_dir = backup_settings.get('backup_directory', os.path.join(os.path.expanduser('~'), 'SaveManager_Backups'))
            os.makedirs(output_dir, exist_ok=True)
            
            archive_path = self.file_processor.create_zip_archive(
                source_paths=source_paths,
                output_path=output_dir,
                archive_name=archive_name,
                progress_callback=compression_progress
            )
            
            archive_size = self.file_processor.get_archive_size(archive_path)
            
            # Count files
            file_count = 0
            for path in source_paths:
                file_count += len(self.file_processor.get_files_in_directory(path))
            
            duration = (datetime.now() - start_time).total_seconds()
            
            # Record backup history
            self.config.add_backup_history({
                'timestamp': datetime.now().isoformat(),
                'archive_name': os.path.basename(archive_path),
                'archive_path': archive_path,
                'size': archive_size,
                'file_count': file_count,
                'directories': dir_names,
                'uploaded': False
            })
            
            return BackupResult(
                success=True,
                status=BackupStatus.COMPLETED,
                archive_path=archive_path,
                archive_size=archive_size,
                file_count=file_count,
                directories=dir_names,
                duration_seconds=duration
            )
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            return BackupResult(
                success=False,
                status=BackupStatus.FAILED,
                error_message=str(e)
            )
        finally:
            self._is_running = False
    
    def upload_backup(
        self,
        archive_path: str,
        progress_callback: Optional[Callable[[str, int, int, str], None]] = None,
        specific_recipients: Optional[List[str]] = None
    ) -> bool:
        """
        Upload a backup archive to Telegram.
        
        Args:
            archive_path: Path to the archive file
            progress_callback: Progress callback function
            specific_recipients: List of chat IDs to send to (None = all enabled)
            
        Returns:
            True if all uploads successful
        """
        if self.telegram_client is None:
            logger.error("Telegram not configured")
            return False
        
        if not os.path.exists(archive_path):
            logger.error(f"Archive not found: {archive_path}")
            return False
        
        archive_size = self.file_processor.get_archive_size(archive_path)
        
        # Get recipients to send to
        if specific_recipients:
            recipients = [r for r in self.config.get_chat_recipients() if r.chat_id in specific_recipients]
        else:
            recipients = self.config.get_enabled_chat_recipients()
            # Fallback to legacy chat_id if no recipients
            if not recipients:
                legacy_chat_id = self.config.get_telegram_config().get('chat_id')
                if legacy_chat_id:
                    from utils.config_manager import ChatRecipient
                    recipients = [ChatRecipient(name="Legacy", chat_id=legacy_chat_id, enabled=True)]
        
        if not recipients:
            logger.error("No recipients configured")
            return False
        
        try:
            total_recipients = len(recipients)
            all_successful = True
            
            for idx, recipient in enumerate(recipients):
                if progress_callback:
                    progress_callback("uploading", 0, 100, f"Uploading to {recipient.name} ({idx+1}/{total_recipients})...")
                
                # Create client for this recipient
                telegram_config = self.config.get_telegram_config()
                from core.telegram_client import TelegramClientSync
                client = TelegramClientSync(
                    bot_token=telegram_config['bot_token'],
                    chat_id=recipient.chat_id
                )
                
                # Check if we need to split the archive
                if not self.file_processor.is_within_telegram_limit(archive_path):
                    logger.info(f"Archive exceeds Telegram limit for {recipient.name}, splitting...")
                    if progress_callback:
                        progress_callback("uploading", 10, 100, f"Splitting archive for {recipient.name}...")
                    
                    parts = self.file_processor.split_archive(archive_path)
                    
                    if progress_callback:
                        progress_callback("uploading", 20, 100, f"Uploading {len(parts)} parts to {recipient.name}...")
                    
                    success, failed = client.send_files(
                        parts,
                        caption_prefix=f"📦 {os.path.basename(archive_path)}"
                    )
                    
                    # Clean up split files
                    for part in parts:
                        try:
                            os.remove(part)
                        except:
                            pass
                    
                    if failed > 0:
                        all_successful = False
                        logger.error(f"Failed to upload to {recipient.name}")
                else:
                    if progress_callback:
                        progress_callback("uploading", 50, 100, f"Uploading to {recipient.name}...")
                    
                    success = client.send_file(
                        archive_path,
                        caption=f"📦 Backup: {os.path.basename(archive_path)}\n💾 Size: {FileProcessor.format_size(archive_size)}\n👤 For: {recipient.name}"
                    )
                    
                    if not success:
                        all_successful = False
                        logger.error(f"Failed to upload to {recipient.name}")
            
            if progress_callback:
                progress_callback("uploading", 100, 100, f"Upload complete to {total_recipients} recipient(s)!")
            
            return all_successful
                
        except Exception as e:
            logger.error(f"Upload failed: {e}")
            return False
    
    def backup_and_upload(
        self,
        directories: Optional[List[DirectoryConfig]] = None,
        progress_callback: Optional[Callable[[str, int, int, str], None]] = None
    ) -> BackupResult:
        """
        Create backup and upload to Telegram in one operation.
        
        Args:
            directories: Directories to backup
            progress_callback: Progress callback
            
        Returns:
            BackupResult with operation details
        """
        # Create backup
        result = self.create_backup(directories, progress_callback=progress_callback)
        
        if not result.success:
            return result
        
        # Upload to Telegram
        if self.telegram_client is not None:
            upload_success = self.upload_backup(result.archive_path, progress_callback)
            
            if upload_success:
                # Update history to mark as uploaded
                history = self.config.get_backup_history()
                if history:
                    history[-1]['uploaded'] = True
                    self.config.save()
                
                # Send notification
                self.telegram_client.send_backup_notification(
                    backup_name=os.path.basename(result.archive_path),
                    file_count=result.file_count,
                    total_size=FileProcessor.format_size(result.archive_size),
                    directories=result.directories
                )
            else:
                result.error_message = "Backup created but upload failed"
        
        return result
    
    def cancel_backup(self) -> None:
        """Request cancellation of current backup operation."""
        self._cancel_requested = True
        logger.info("Backup cancellation requested")
    
    @property
    def is_running(self) -> bool:
        """Check if backup is currently running."""
        return self._is_running
    
    def get_backup_history(self) -> List[Dict]:
        """Get backup history."""
        return self.config.get_backup_history()
    
    def restore_from_archive(
        self,
        archive_path: str,
        destination: Optional[str] = None,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> bool:
        """
        Restore files from a backup archive.
        
        Args:
            archive_path: Path to the backup archive
            destination: Extraction destination (default: original locations)
            progress_callback: Progress callback
            
        Returns:
            True if successful
        """
        if destination is None:
            destination = os.path.dirname(archive_path)
        
        return self.file_processor.extract_archive(
            archive_path,
            destination,
            progress_callback
        )
