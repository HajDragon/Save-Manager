"""
Main Window - Primary application window for Save Manager.
"""

import customtkinter as ctk
from tkinter import messagebox, filedialog
import threading
from datetime import datetime
from typing import Optional
import os

from gui.directory_manager import DirectoryManagerFrame
from gui.settings_dialog import SettingsDialog
from core.backup_manager import BackupManager, BackupStatus
from core.file_processor import FileProcessor
from utils.config_manager import ConfigManager
from utils.scheduler import BackupScheduler
from utils.logger import setup_logger, get_logger

logger = get_logger(__name__)


class BackupProgressDialog(ctk.CTkToplevel):
    """Progress dialog for backup operations."""
    
    def __init__(self, master, title: str = "Backup in Progress"):
        super().__init__(master)
        
        self.title(title)
        self.geometry("400x200")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        
        # Center on parent
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - 400) // 2
        y = master.winfo_rooty() + (master.winfo_height() - 200) // 2
        self.geometry(f"+{x}+{y}")
        
        # Prevent closing
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        
        self._cancelled = False
        self._create_widgets()
    
    def _create_widgets(self):
        """Create progress widgets."""
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=30)
        
        # Status label
        self.status_label = ctk.CTkLabel(
            container,
            text="Preparing backup...",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.status_label.pack(pady=(0, 10))
        
        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(container, width=340)
        self.progress_bar.pack(pady=(0, 10))
        self.progress_bar.set(0)
        
        # Detail label
        self.detail_label = ctk.CTkLabel(
            container,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60")
        )
        self.detail_label.pack(pady=(0, 20))
        
        # Cancel button
        self.cancel_btn = ctk.CTkButton(
            container,
            text="Cancel",
            width=100,
            fg_color="transparent",
            border_width=1,
            command=self._on_cancel
        )
        self.cancel_btn.pack()
    
    def update_progress(self, stage: str, current: int, total: int, message: str):
        """Update progress display."""
        stage_labels = {
            "compressing": "📦 Creating Archive",
            "uploading": "📤 Uploading to Telegram",
            "complete": "✅ Complete"
        }
        
        self.status_label.configure(text=stage_labels.get(stage, stage))
        self.progress_bar.set(current / total if total > 0 else 0)
        self.detail_label.configure(text=message)
        self.update()
    
    def _on_cancel(self):
        """Handle cancel button."""
        self._cancelled = True
        self.cancel_btn.configure(state="disabled", text="Cancelling...")
    
    @property
    def cancelled(self) -> bool:
        return self._cancelled


class HistoryPanel(ctk.CTkFrame):
    """Panel showing backup history."""
    
    def __init__(self, master, config_manager: ConfigManager, **kwargs):
        super().__init__(master, **kwargs)
        
        self.config = config_manager
        self.configure(fg_color="transparent")
        
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(
            header,
            text="📜 Backup History",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(side="left")
        
        ctk.CTkButton(
            header,
            text="Clear",
            width=60,
            height=28,
            fg_color="transparent",
            border_width=1,
            command=self._clear_history
        ).pack(side="right")
        
        # List container
        self.list_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=("gray95", "gray13"),
            corner_radius=10,
            height=200
        )
        self.list_frame.pack(fill="both", expand=True)
        
        self.refresh()
    
    def refresh(self):
        """Refresh history list."""
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        
        history = self.config.get_backup_history()
        
        if not history:
            ctk.CTkLabel(
                self.list_frame,
                text="No backups yet",
                text_color=("gray50", "gray60")
            ).pack(pady=20)
            return
        
        # Show recent backups (newest first)
        for entry in reversed(history[-10:]):
            self._create_history_item(entry)
    
    def _create_history_item(self, entry: dict):
        """Create a history item widget."""
        item = ctk.CTkFrame(self.list_frame, fg_color=("gray90", "gray17"), corner_radius=6)
        item.pack(fill="x", padx=5, pady=3)
        
        # Format timestamp
        try:
            timestamp = datetime.fromisoformat(entry['timestamp'])
            time_str = timestamp.strftime("%Y-%m-%d %H:%M")
        except:
            time_str = entry.get('timestamp', 'Unknown')
        
        # Info
        info_frame = ctk.CTkFrame(item, fg_color="transparent")
        info_frame.pack(fill="x", padx=10, pady=8)
        
        ctk.CTkLabel(
            info_frame,
            text=entry.get('archive_name', 'Unknown'),
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w"
        ).pack(anchor="w")
        
        details = f"{time_str} • {entry.get('file_count', 0)} files • {FileProcessor.format_size(entry.get('size', 0))}"
        uploaded = " • ✅ Uploaded" if entry.get('uploaded') else ""
        
        ctk.CTkLabel(
            info_frame,
            text=details + uploaded,
            font=ctk.CTkFont(size=10),
            text_color=("gray50", "gray60"),
            anchor="w"
        ).pack(anchor="w")
    
    def _clear_history(self):
        """Clear backup history."""
        if messagebox.askyesno("Clear History", "Clear all backup history?"):
            self.config.clear_backup_history()
            self.refresh()


class MainWindow(ctk.CTk):
    """Main application window."""
    
    APP_NAME = "Save Manager"
    VERSION = "1.0.0"
    
    def __init__(self):
        super().__init__()
        
        # Initialize logger
        setup_logger()
        logger.info(f"Starting {self.APP_NAME} v{self.VERSION}")
        
        # Initialize configuration
        self.config = ConfigManager()
        
        # Initialize backup manager
        self.backup_manager = BackupManager(self.config)
        
        # Initialize scheduler
        self.scheduler = BackupScheduler(self._scheduled_backup)
        
        # Configure window
        self._configure_window()
        
        # Create UI
        self._create_widgets()
        
        # Start scheduler if enabled
        self._start_scheduler()
        
        # Handle first run
        if self.config.is_first_run():
            self.after(500, self._show_welcome)
    
    def _configure_window(self):
        """Configure main window."""
        self.title(f"☁️ {self.APP_NAME}")
        self.geometry("900x700")
        self.minsize(800, 600)
        
        # Set theme
        ctk.set_appearance_mode(self.config.get_theme())
        ctk.set_default_color_theme("blue")
        
        # Grid configuration
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_close)
    
    def _create_widgets(self):
        """Create main UI widgets."""
        # Header
        self._create_header()
        
        # Main content area
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(0, weight=1)
        
        # Left panel - Directory manager
        self.directory_manager = DirectoryManagerFrame(content, self.config)
        self.directory_manager.grid(row=0, column=0, sticky="nsew")
        
        # Bottom panel
        bottom_panel = ctk.CTkFrame(content, fg_color="transparent")
        bottom_panel.grid(row=1, column=0, sticky="ew", pady=(15, 0))
        bottom_panel.grid_columnconfigure(0, weight=1)
        
        # History panel
        self.history_panel = HistoryPanel(bottom_panel, self.config)
        self.history_panel.grid(row=0, column=0, sticky="ew")
        
        # Status bar
        self._create_status_bar()
    
    def _create_header(self):
        """Create header with title and action buttons."""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        header.grid_columnconfigure(1, weight=1)
        
        # Logo and title
        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.grid(row=0, column=0, sticky="w")
        
        ctk.CTkLabel(
            title_frame,
            text="☁️",
            font=ctk.CTkFont(size=32)
        ).pack(side="left", padx=(0, 10))
        
        title_text = ctk.CTkFrame(title_frame, fg_color="transparent")
        title_text.pack(side="left")
        
        ctk.CTkLabel(
            title_text,
            text=self.APP_NAME,
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            title_text,
            text="Backup your files to Telegram",
            font=ctk.CTkFont(size=12),
            text_color=("gray50", "gray60")
        ).pack(anchor="w")
        
        # Action buttons
        btn_frame = ctk.CTkFrame(header, fg_color="transparent")
        btn_frame.grid(row=0, column=2, sticky="e")
        
        # Settings button
        self.settings_btn = ctk.CTkButton(
            btn_frame,
            text="⚙️ Settings",
            width=110,
            height=36,
            fg_color="transparent",
            border_width=1,
            command=self._open_settings
        )
        self.settings_btn.pack(side="left", padx=(0, 10))
        
        # Backup button (main action)
        self.backup_btn = ctk.CTkButton(
            btn_frame,
            text="🚀 Backup Now",
            width=140,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._start_backup
        )
        self.backup_btn.pack(side="left")
    
    def _create_status_bar(self):
        """Create status bar at bottom."""
        status_bar = ctk.CTkFrame(self, fg_color=("gray90", "gray17"), height=30)
        status_bar.grid(row=2, column=0, sticky="ew")
        status_bar.grid_columnconfigure(1, weight=1)
        
        # Telegram status
        self.telegram_status = ctk.CTkLabel(
            status_bar,
            text="",
            font=ctk.CTkFont(size=11)
        )
        self.telegram_status.pack(side="left", padx=15, pady=5)
        self._update_telegram_status()
        
        # Scheduler status
        self.scheduler_status = ctk.CTkLabel(
            status_bar,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60")
        )
        self.scheduler_status.pack(side="right", padx=15, pady=5)
        self._update_scheduler_status()
    
    def _update_telegram_status(self):
        """Update Telegram connection status indicator."""
        if self.config.is_telegram_configured():
            recipients = self.config.get_enabled_chat_recipients()
            count = len(recipients)
            if count > 0:
                self.telegram_status.configure(text=f"🟢 Telegram: {count} recipient{'s' if count != 1 else ''} enabled")
            else:
                self.telegram_status.configure(text="🟡 Telegram configured - Add recipients in Settings")
        else:
            self.telegram_status.configure(text="🔴 Telegram not configured - Click Settings")
    
    def _update_scheduler_status(self):
        """Update scheduler status indicator."""
        settings = self.config.get_backup_settings()
        if settings.get('auto_backup_enabled'):
            next_run = self.scheduler.get_next_run_str()
            self.scheduler_status.configure(text=f"⏰ Next backup: {next_run}")
        else:
            self.scheduler_status.configure(text="⏰ Auto-backup disabled")
    
    def _start_scheduler(self):
        """Start the backup scheduler if enabled."""
        settings = self.config.get_backup_settings()
        if settings.get('auto_backup_enabled'):
            self.scheduler.set_schedule(
                interval=settings.get('auto_backup_interval', 'daily'),
                time_str=settings.get('auto_backup_time', '02:00'),
                enabled=True
            )
            self.scheduler.start()
    
    def _scheduled_backup(self):
        """Execute scheduled backup."""
        logger.info("Executing scheduled backup")
        try:
            result = self.backup_manager.backup_and_upload()
            if result.success:
                logger.info(f"Scheduled backup completed: {result.archive_path}")
            else:
                logger.error(f"Scheduled backup failed: {result.error_message}")
        except Exception as e:
            logger.error(f"Scheduled backup error: {e}")
    
    def _start_backup(self):
        """Start backup operation."""
        # Check if Telegram is configured
        if not self.config.is_telegram_configured():
            if messagebox.askyesno(
                "Telegram Not Configured",
                "Telegram is not configured. Would you like to configure it now?\n\n"
                "You can also backup locally without uploading."
            ):
                self._open_settings()
                return
        
        # Check for directories
        directories = self.directory_manager.get_selected_directories()
        if not directories:
            messagebox.showwarning(
                "No Directories",
                "Please add and enable at least one directory to backup."
            )
            return
        
        # Show size estimate
        size_info = self.backup_manager.calculate_backup_size(directories)
        
        confirm_msg = (
            f"Ready to backup:\n\n"
            f"📁 Directories: {len(directories)}\n"
            f"📄 Files: {size_info['total_files']}\n"
            f"💾 Size: {size_info['total_size_formatted']}\n"
            f"📦 Estimated compressed: {size_info['estimated_compressed']}\n\n"
            f"Continue?"
        )
        
        if not messagebox.askyesno("Confirm Backup", confirm_msg):
            return
        
        # Create progress dialog
        progress = BackupProgressDialog(self)
        
        # Disable backup button
        self.backup_btn.configure(state="disabled")
        
        def backup_thread():
            """Run backup in background thread."""
            try:
                def progress_callback(stage, current, total, message):
                    if progress.cancelled:
                        self.backup_manager.cancel_backup()
                        return
                    self.after(0, lambda: progress.update_progress(stage, current, total, message))
                
                result = self.backup_manager.backup_and_upload(
                    directories=directories,
                    progress_callback=progress_callback
                )
                
                self.after(0, lambda: self._backup_complete(result, progress))
                
            except Exception as e:
                logger.error(f"Backup error: {e}")
                self.after(0, lambda: self._backup_error(str(e), progress))
        
        threading.Thread(target=backup_thread, daemon=True).start()
    
    def _backup_complete(self, result, progress: BackupProgressDialog):
        """Handle backup completion."""
        progress.destroy()
        self.backup_btn.configure(state="normal")
        
        if result.success:
            messagebox.showinfo(
                "Backup Complete",
                f"✅ Backup successful!\n\n"
                f"📦 Archive: {os.path.basename(result.archive_path)}\n"
                f"📄 Files: {result.file_count}\n"
                f"💾 Size: {FileProcessor.format_size(result.archive_size)}\n"
                f"⏱️ Time: {result.duration_seconds:.1f}s"
            )
        else:
            messagebox.showerror(
                "Backup Failed",
                f"❌ Backup failed:\n\n{result.error_message}"
            )
        
        # Refresh history
        self.history_panel.refresh()
    
    def _backup_error(self, error: str, progress: BackupProgressDialog):
        """Handle backup error."""
        progress.destroy()
        self.backup_btn.configure(state="normal")
        messagebox.showerror("Backup Error", f"An error occurred:\n\n{error}")
    
    def _open_settings(self):
        """Open settings dialog."""
        dialog = SettingsDialog(self, self.config)
        dialog.wait_window()
        
        # Refresh after settings close
        self._update_telegram_status()
        self._update_scheduler_status()
        self.backup_manager.refresh_telegram_client()
        
        # Update scheduler
        settings = self.config.get_backup_settings()
        self.scheduler.set_schedule(
            interval=settings.get('auto_backup_interval', 'daily'),
            time_str=settings.get('auto_backup_time', '02:00'),
            enabled=settings.get('auto_backup_enabled', False)
        )
    
    def _show_welcome(self):
        """Show welcome message on first run."""
        messagebox.showinfo(
            "Welcome to Save Manager!",
            "👋 Welcome to Save Manager!\n\n"
            "Get started:\n"
            "1. Click 'Settings' to configure your Telegram bot\n"
            "2. Add directories you want to backup\n"
            "3. Click 'Backup Now' to start\n\n"
            "Your saves will be safely stored in Telegram!"
        )
        self.config.mark_first_run_complete()
    
    def _on_close(self):
        """Handle window close."""
        # Stop scheduler
        self.scheduler.stop()
        
        # Save window geometry
        self.config.set_app_setting('window_geometry', self.geometry())
        
        logger.info("Application closing")
        self.destroy()


def main():
    """Application entry point."""
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
