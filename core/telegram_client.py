"""
Telegram Client module for sending files to Telegram bot.
"""

import asyncio
import os
from typing import Optional, Callable, List
from pathlib import Path

try:
    from telegram import Bot
    from telegram.error import TelegramError
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False

from utils.logger import get_logger

logger = get_logger(__name__)


class TelegramClient:
    """Handles Telegram bot communication for file uploads and downloads."""
    
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB Telegram limit
    
    def __init__(self, bot_token: str, chat_id: str):
        """
        Initialize TelegramClient.
        
        Args:
            bot_token: Telegram bot API token from @BotFather
            chat_id: Target chat ID for sending files
        """
        if not TELEGRAM_AVAILABLE:
            raise ImportError("python-telegram-bot package not installed. Run: pip install python-telegram-bot")
        
        self.bot_token = bot_token
        self.chat_id = chat_id
        self._bot = None
    
    @property
    def bot(self) -> 'Bot':
        """Lazy initialization of bot instance."""
        if self._bot is None:
            self._bot = Bot(token=self.bot_token)
        return self._bot
    
    async def verify_connection(self) -> bool:
        """
        Verify bot token and connection to Telegram.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            me = await self.bot.get_me()
            logger.info(f"Connected to Telegram bot: @{me.username}")
            return True
        except TelegramError as e:
            logger.error(f"Failed to connect to Telegram: {e}")
            return False
    
    async def send_file(
        self,
        file_path: str,
        caption: Optional[str] = None,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> bool:
        """
        Send a file to the configured chat.
        
        Args:
            file_path: Path to the file to send
            caption: Optional caption for the file
            progress_callback: Callback(bytes_sent, total_bytes) for progress updates
            
        Returns:
            True if successful, False otherwise
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            logger.error(f"File does not exist: {file_path}")
            return False
        
        file_size = file_path.stat().st_size
        
        if file_size > self.MAX_FILE_SIZE:
            logger.error(f"File too large for Telegram: {file_size} bytes (max: {self.MAX_FILE_SIZE})")
            return False
        
        try:
            with open(file_path, 'rb') as f:
                await self.bot.send_document(
                    chat_id=self.chat_id,
                    document=f,
                    caption=caption or f"📁 Backup: {file_path.name}",
                    filename=file_path.name
                )
            
            logger.info(f"Successfully sent file: {file_path.name}")
            return True
            
        except TelegramError as e:
            logger.error(f"Failed to send file: {e}")
            return False
    
    async def send_files(
        self,
        file_paths: List[str],
        caption_prefix: Optional[str] = None,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> tuple[int, int]:
        """
        Send multiple files to the configured chat.
        
        Args:
            file_paths: List of file paths to send
            caption_prefix: Prefix for file captions
            progress_callback: Callback(current_file, total_files, filename) for progress
            
        Returns:
            Tuple of (successful_count, failed_count)
        """
        total = len(file_paths)
        successful = 0
        failed = 0
        
        for index, file_path in enumerate(file_paths):
            filename = os.path.basename(file_path)
            caption = f"{caption_prefix} - Part {index + 1}/{total}" if caption_prefix else None
            
            if progress_callback:
                progress_callback(index + 1, total, filename)
            
            if await self.send_file(file_path, caption):
                successful += 1
            else:
                failed += 1
            
            # Rate limiting: Telegram allows 20 messages/minute to same chat
            if index < total - 1:
                await asyncio.sleep(0.5)
        
        return successful, failed
    
    async def send_message(self, text: str) -> bool:
        """
        Send a text message to the configured chat.
        
        Args:
            text: Message text
            
        Returns:
            True if successful, False otherwise
        """
        try:
            await self.bot.send_message(chat_id=self.chat_id, text=text)
            return True
        except TelegramError as e:
            logger.error(f"Failed to send message: {e}")
            return False
    
    async def send_backup_notification(
        self,
        backup_name: str,
        file_count: int,
        total_size: str,
        directories: List[str]
    ) -> bool:
        """
        Send a formatted backup notification message.
        
        Args:
            backup_name: Name of the backup
            file_count: Number of files in backup
            total_size: Human-readable size string
            directories: List of backed up directories
            
        Returns:
            True if successful
        """
        dirs_text = "\n".join([f"  📂 {d}" for d in directories[:5]])
        if len(directories) > 5:
            dirs_text += f"\n  ... and {len(directories) - 5} more"
        
        message = f"""
🔄 **Backup Complete**

📦 **Archive:** {backup_name}
📊 **Files:** {file_count}
💾 **Size:** {total_size}

**Directories:**
{dirs_text}

✅ Backup uploaded successfully!
        """.strip()
        
        return await self.send_message(message)
    
    async def get_chat_info(self) -> Optional[dict]:
        """Get information about the configured chat."""
        try:
            chat = await self.bot.get_chat(self.chat_id)
            return {
                'id': chat.id,
                'type': chat.type,
                'title': getattr(chat, 'title', None) or getattr(chat, 'username', 'Private Chat')
            }
        except TelegramError as e:
            logger.error(f"Failed to get chat info: {e}")
            return None


def run_async(coro):
    """Helper to run async code from sync context."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # If loop is already running (e.g., in Jupyter), use nest_asyncio or create task
            import nest_asyncio
            nest_asyncio.apply()
            return loop.run_until_complete(coro)
        else:
            return loop.run_until_complete(coro)
    except RuntimeError:
        # No event loop, create one
        return asyncio.run(coro)


class TelegramClientSync:
    """Synchronous wrapper for TelegramClient for easier GUI integration."""
    
    def __init__(self, bot_token: str, chat_id: str):
        self._client = TelegramClient(bot_token, chat_id)
    
    def verify_connection(self) -> bool:
        return run_async(self._client.verify_connection())
    
    def send_file(self, file_path: str, caption: Optional[str] = None) -> bool:
        return run_async(self._client.send_file(file_path, caption))
    
    def send_files(self, file_paths: List[str], caption_prefix: Optional[str] = None) -> tuple[int, int]:
        return run_async(self._client.send_files(file_paths, caption_prefix))
    
    def send_message(self, text: str) -> bool:
        return run_async(self._client.send_message(text))
    
    def send_backup_notification(
        self,
        backup_name: str,
        file_count: int,
        total_size: str,
        directories: List[str]
    ) -> bool:
        return run_async(self._client.send_backup_notification(
            backup_name, file_count, total_size, directories
        ))
    
    def get_chat_info(self) -> Optional[dict]:
        return run_async(self._client.get_chat_info())
