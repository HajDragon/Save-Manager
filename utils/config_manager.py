"""
Configuration Manager for persistent settings storage.
"""

import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime
import copy


@dataclass
class DirectoryConfig:
    """Configuration for a tracked directory."""
    path: str
    name: str
    enabled: bool = True
    exclude_patterns: List[str] = field(default_factory=list)
    last_backup: Optional[str] = None
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'DirectoryConfig':
        return cls(**data)


@dataclass
class ChatRecipient:
    """A Telegram chat recipient."""
    name: str
    chat_id: str
    enabled: bool = True
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ChatRecipient':
        return cls(**data)


@dataclass
class TelegramConfig:
    """Telegram bot configuration."""
    bot_token: str = ""
    chat_id: str = ""  # Legacy single chat ID (for backwards compatibility)
    recipients: List[Dict] = field(default_factory=list)  # List of ChatRecipient dicts
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'TelegramConfig':
        return cls(**data)


@dataclass 
class BackupSettings:
    """Backup operation settings."""
    compression_level: int = 6
    include_timestamp: bool = True
    auto_backup_enabled: bool = False
    auto_backup_interval: str = "daily"  # hourly, daily, weekly
    auto_backup_time: str = "02:00"
    backup_directory: str = ""
    max_history_entries: int = 50
    
    def __post_init__(self):
        if not self.backup_directory:
            self.backup_directory = os.path.join(
                os.path.expanduser('~'), 
                'SaveManager', 
                'backups'
            )
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'BackupSettings':
        return cls(**data)


class ConfigManager:
    """Manages application configuration with JSON persistence."""
    
    DEFAULT_CONFIG_DIR = os.path.join(os.path.expanduser('~'), 'SaveManager')
    CONFIG_FILENAME = 'config.json'
    
    def __init__(self, config_dir: Optional[str] = None):
        """
        Initialize ConfigManager.
        
        Args:
            config_dir: Directory for config file (default: ~/SaveManager)
        """
        self.config_dir = config_dir or self.DEFAULT_CONFIG_DIR
        self.config_path = os.path.join(self.config_dir, self.CONFIG_FILENAME)
        
        # Initialize default config
        self._config = {
            'telegram': TelegramConfig().to_dict(),
            'directories': [],
            'backup_settings': BackupSettings().to_dict(),
            'backup_history': [],
            'app_settings': {
                'theme': 'dark',
                'window_geometry': None,
                'first_run': True
            }
        }
        
        # Load existing config
        self.load()
    
    def load(self) -> bool:
        """
        Load configuration from file.
        
        Returns:
            True if loaded successfully, False if using defaults
        """
        if not os.path.exists(self.config_path):
            return False
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
            
            # Merge with defaults to handle missing keys
            self._merge_config(loaded)
            return True
            
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading config: {e}")
            return False
    
    def _merge_config(self, loaded: dict) -> None:
        """Merge loaded config with defaults."""
        for key, value in loaded.items():
            if key in self._config:
                if isinstance(value, dict) and isinstance(self._config[key], dict):
                    self._config[key].update(value)
                else:
                    self._config[key] = value
    
    def save(self) -> bool:
        """
        Save configuration to file.
        
        Returns:
            True if saved successfully
        """
        try:
            os.makedirs(self.config_dir, exist_ok=True)
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
            
            return True
            
        except IOError as e:
            print(f"Error saving config: {e}")
            return False
    
    # Telegram Configuration
    def get_telegram_config(self) -> dict:
        """Get Telegram configuration."""
        return self._config['telegram'].copy()
    
    def set_telegram_config(self, bot_token: str, chat_id: str = "") -> None:
        """Set Telegram bot token (legacy method for single chat)."""
        self._config['telegram']['bot_token'] = bot_token
        if chat_id:
            self._config['telegram']['chat_id'] = chat_id
        self.save()
    
    def is_telegram_configured(self) -> bool:
        """Check if Telegram is properly configured."""
        config = self._config['telegram']
        has_token = bool(config.get('bot_token'))
        has_recipients = bool(self.get_chat_recipients())
        has_legacy_chat = bool(config.get('chat_id'))
        return has_token and (has_recipients or has_legacy_chat)
    
    # Chat Recipients Management
    def get_chat_recipients(self) -> List[ChatRecipient]:
        """Get all chat recipients."""
        recipients = self._config['telegram'].get('recipients', [])
        return [ChatRecipient.from_dict(r) for r in recipients]
    
    def add_chat_recipient(self, recipient: ChatRecipient) -> None:
        """Add a chat recipient."""
        if 'recipients' not in self._config['telegram']:
            self._config['telegram']['recipients'] = []
        
        # Check for duplicates
        for r in self._config['telegram']['recipients']:
            if r['chat_id'] == recipient.chat_id:
                return
        
        self._config['telegram']['recipients'].append(recipient.to_dict())
        self.save()
    
    def remove_chat_recipient(self, chat_id: str) -> bool:
        """Remove a chat recipient by chat ID."""
        recipients = self._config['telegram'].get('recipients', [])
        for i, r in enumerate(recipients):
            if r['chat_id'] == chat_id:
                del self._config['telegram']['recipients'][i]
                self.save()
                return True
        return False
    
    def update_chat_recipient(self, chat_id: str, **kwargs) -> bool:
        """Update a chat recipient's properties."""
        recipients = self._config['telegram'].get('recipients', [])
        for r in recipients:
            if r['chat_id'] == chat_id:
                r.update(kwargs)
                self.save()
                return True
        return False
    
    def toggle_chat_recipient(self, chat_id: str) -> bool:
        """Toggle a chat recipient's enabled status."""
        recipients = self._config['telegram'].get('recipients', [])
        for r in recipients:
            if r['chat_id'] == chat_id:
                r['enabled'] = not r['enabled']
                self.save()
                return r['enabled']
        return False
    
    def get_enabled_chat_recipients(self) -> List[ChatRecipient]:
        """Get all enabled chat recipients."""
        return [r for r in self.get_chat_recipients() if r.enabled]
    
    def migrate_legacy_chat_id(self) -> None:
        """Migrate old single chat_id to new recipients list."""
        chat_id = self._config['telegram'].get('chat_id', '')
        if chat_id and not self._config['telegram'].get('recipients'):
            recipient = ChatRecipient(
                name="Me",
                chat_id=chat_id,
                enabled=True
            )
            self._config['telegram']['recipients'] = [recipient.to_dict()]
            self.save()
    
    # Directory Management
    def get_directories(self) -> List[DirectoryConfig]:
        """Get all tracked directories."""
        return [DirectoryConfig.from_dict(d) for d in self._config['directories']]
    
    def add_directory(self, directory: DirectoryConfig) -> None:
        """Add a directory to track."""
        # Check for duplicates
        for d in self._config['directories']:
            if d['path'] == directory.path:
                return
        
        self._config['directories'].append(directory.to_dict())
        self.save()
    
    def remove_directory(self, path: str) -> bool:
        """Remove a directory from tracking."""
        for i, d in enumerate(self._config['directories']):
            if d['path'] == path:
                del self._config['directories'][i]
                self.save()
                return True
        return False
    
    def update_directory(self, path: str, **kwargs) -> bool:
        """Update directory configuration."""
        for d in self._config['directories']:
            if d['path'] == path:
                d.update(kwargs)
                self.save()
                return True
        return False
    
    def toggle_directory(self, path: str) -> bool:
        """Toggle directory enabled status."""
        for d in self._config['directories']:
            if d['path'] == path:
                d['enabled'] = not d['enabled']
                self.save()
                return d['enabled']
        return False
    
    def reorder_directories(self, paths: List[str]) -> None:
        """Reorder directories based on path list."""
        path_to_dir = {d['path']: d for d in self._config['directories']}
        self._config['directories'] = [path_to_dir[p] for p in paths if p in path_to_dir]
        self.save()
    
    # Backup Settings
    def get_backup_settings(self) -> dict:
        """Get backup settings."""
        return self._config['backup_settings'].copy()
    
    def set_backup_settings(self, **kwargs) -> None:
        """Update backup settings."""
        self._config['backup_settings'].update(kwargs)
        self.save()
    
    # Backup History
    def get_backup_history(self) -> List[dict]:
        """Get backup history."""
        return self._config['backup_history'].copy()
    
    def add_backup_history(self, entry: dict) -> None:
        """Add entry to backup history."""
        self._config['backup_history'].append(entry)
        
        # Trim history if too long
        max_entries = self._config['backup_settings'].get('max_history_entries', 50)
        if len(self._config['backup_history']) > max_entries:
            self._config['backup_history'] = self._config['backup_history'][-max_entries:]
        
        self.save()
    
    def clear_backup_history(self) -> None:
        """Clear backup history."""
        self._config['backup_history'] = []
        self.save()
    
    # App Settings
    def get_app_settings(self) -> dict:
        """Get application settings."""
        return self._config['app_settings'].copy()
    
    def set_app_setting(self, key: str, value: Any) -> None:
        """Set an application setting."""
        self._config['app_settings'][key] = value
        self.save()
    
    def get_theme(self) -> str:
        """Get current theme."""
        return self._config['app_settings'].get('theme', 'dark')
    
    def set_theme(self, theme: str) -> None:
        """Set application theme."""
        self._config['app_settings']['theme'] = theme
        self.save()
    
    def is_first_run(self) -> bool:
        """Check if this is the first run."""
        return self._config['app_settings'].get('first_run', True)
    
    def mark_first_run_complete(self) -> None:
        """Mark first run as complete."""
        self._config['app_settings']['first_run'] = False
        self.save()
    
    # Export/Import
    def export_config(self, path: str) -> bool:
        """Export configuration to a file."""
        try:
            config_copy = copy.deepcopy(self._config)
            # Remove sensitive data
            config_copy['telegram']['bot_token'] = ''
            
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(config_copy, f, indent=2)
            return True
        except IOError:
            return False
    
    def import_config(self, path: str) -> bool:
        """Import configuration from a file."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                imported = json.load(f)
            
            # Keep existing Telegram token if not in import
            if not imported.get('telegram', {}).get('bot_token'):
                imported['telegram']['bot_token'] = self._config['telegram']['bot_token']
            
            self._merge_config(imported)
            self.save()
            return True
        except (IOError, json.JSONDecodeError):
            return False
