"""
File Processor module for handling file operations, filtering, and zip creation.
"""

import os
import zipfile
import fnmatch
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Callable
import tempfile
import hashlib

from utils.logger import get_logger

logger = get_logger(__name__)


class FileProcessor:
    """Handles file filtering, compression, and zip archive creation."""
    
    DEFAULT_EXCLUDE_PATTERNS = [
        '*.tmp', '*.temp', '*.cache', '*.log',
        'Thumbs.db', '.DS_Store', 'desktop.ini',
        '__pycache__', '*.pyc', '.git'
    ]
    
    MAX_TELEGRAM_SIZE = 50 * 1024 * 1024  # 50MB limit
    
    def __init__(self, compression_level: int = 6):
        """
        Initialize FileProcessor.
        
        Args:
            compression_level: ZIP compression level (0-9, higher = more compression)
        """
        self.compression_level = compression_level
        self.exclude_patterns = self.DEFAULT_EXCLUDE_PATTERNS.copy()
    
    def set_exclude_patterns(self, patterns: List[str]) -> None:
        """Set custom exclude patterns."""
        self.exclude_patterns = patterns
    
    def add_exclude_pattern(self, pattern: str) -> None:
        """Add a pattern to exclude list."""
        if pattern not in self.exclude_patterns:
            self.exclude_patterns.append(pattern)
    
    def should_exclude(self, file_path: str) -> bool:
        """Check if file should be excluded based on patterns."""
        file_name = os.path.basename(file_path)
        for pattern in self.exclude_patterns:
            if fnmatch.fnmatch(file_name, pattern):
                return True
            if fnmatch.fnmatch(file_path, pattern):
                return True
        return False
    
    def get_files_in_directory(self, directory: str, recursive: bool = True) -> List[str]:
        """
        Get all files in directory that aren't excluded.
        
        Args:
            directory: Path to directory
            recursive: Whether to search subdirectories
            
        Returns:
            List of file paths
        """
        files = []
        directory = Path(directory)
        
        if not directory.exists():
            logger.warning(f"Directory does not exist: {directory}")
            return files
        
        if recursive:
            for root, dirs, filenames in os.walk(directory):
                # Filter out excluded directories
                dirs[:] = [d for d in dirs if not self.should_exclude(d)]
                
                for filename in filenames:
                    file_path = os.path.join(root, filename)
                    if not self.should_exclude(file_path):
                        files.append(file_path)
        else:
            for item in directory.iterdir():
                if item.is_file() and not self.should_exclude(str(item)):
                    files.append(str(item))
        
        return files
    
    def calculate_file_hash(self, file_path: str) -> str:
        """Calculate MD5 hash of a file for verification."""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def create_zip_archive(
        self,
        source_paths: List[str],
        output_path: Optional[str] = None,
        archive_name: Optional[str] = None,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> str:
        """
        Create a zip archive from source files/directories.
        
        Args:
            source_paths: List of file or directory paths to include
            output_path: Directory to save the zip file (default: temp directory)
            archive_name: Name for the archive (default: timestamp-based)
            progress_callback: Callback function(current, total, filename) for progress updates
            
        Returns:
            Path to the created zip file
        """
        if output_path is None:
            output_path = tempfile.gettempdir()
        
        if archive_name is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            archive_name = f"backup_{timestamp}.zip"
        
        if not archive_name.endswith('.zip'):
            archive_name += '.zip'
        
        zip_path = os.path.join(output_path, archive_name)
        
        # Collect all files to archive
        all_files = []
        for path in source_paths:
            if os.path.isfile(path):
                all_files.append((path, os.path.basename(path)))
            elif os.path.isdir(path):
                dir_name = os.path.basename(path)
                for file_path in self.get_files_in_directory(path):
                    rel_path = os.path.relpath(file_path, os.path.dirname(path))
                    all_files.append((file_path, rel_path))
        
        total_files = len(all_files)
        
        # Create zip archive
        compression = zipfile.ZIP_DEFLATED
        with zipfile.ZipFile(zip_path, 'w', compression, compresslevel=self.compression_level) as zipf:
            for index, (file_path, arc_name) in enumerate(all_files):
                try:
                    zipf.write(file_path, arc_name)
                    if progress_callback:
                        progress_callback(index + 1, total_files, os.path.basename(file_path))
                except Exception as e:
                    logger.error(f"Error adding file to archive: {file_path} - {e}")
        
        logger.info(f"Created zip archive: {zip_path} ({total_files} files)")
        return zip_path
    
    def get_archive_size(self, zip_path: str) -> int:
        """Get the size of a zip archive in bytes."""
        return os.path.getsize(zip_path)
    
    def is_within_telegram_limit(self, zip_path: str) -> bool:
        """Check if archive is within Telegram's 50MB limit."""
        return self.get_archive_size(zip_path) <= self.MAX_TELEGRAM_SIZE
    
    def split_archive(
        self,
        zip_path: str,
        max_size: int = None,
        output_dir: Optional[str] = None
    ) -> List[str]:
        """
        Split a large archive into smaller parts.
        
        Args:
            zip_path: Path to the original zip file
            max_size: Maximum size per part (default: 45MB to leave buffer)
            output_dir: Directory for output files
            
        Returns:
            List of paths to split archive parts
        """
        if max_size is None:
            max_size = 45 * 1024 * 1024  # 45MB to leave buffer
        
        if output_dir is None:
            output_dir = os.path.dirname(zip_path)
        
        base_name = os.path.splitext(os.path.basename(zip_path))[0]
        parts = []
        
        with open(zip_path, 'rb') as f:
            part_num = 1
            while True:
                chunk = f.read(max_size)
                if not chunk:
                    break
                
                part_path = os.path.join(output_dir, f"{base_name}_part{part_num:03d}.zip")
                with open(part_path, 'wb') as part_file:
                    part_file.write(chunk)
                
                parts.append(part_path)
                part_num += 1
        
        logger.info(f"Split archive into {len(parts)} parts")
        return parts
    
    def extract_archive(
        self,
        zip_path: str,
        destination: str,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> bool:
        """
        Extract a zip archive to destination.
        
        Args:
            zip_path: Path to the zip file
            destination: Extraction destination directory
            progress_callback: Callback for progress updates
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with zipfile.ZipFile(zip_path, 'r') as zipf:
                members = zipf.namelist()
                total = len(members)
                
                for index, member in enumerate(members):
                    zipf.extract(member, destination)
                    if progress_callback:
                        progress_callback(index + 1, total, member)
            
            logger.info(f"Extracted archive to: {destination}")
            return True
        except Exception as e:
            logger.error(f"Error extracting archive: {e}")
            return False
    
    def get_directory_size(self, directory: str) -> int:
        """Calculate total size of directory in bytes."""
        total_size = 0
        for file_path in self.get_files_in_directory(directory):
            total_size += os.path.getsize(file_path)
        return total_size
    
    @staticmethod
    def format_size(size_bytes: int) -> str:
        """Format bytes to human-readable string."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.2f} TB"
