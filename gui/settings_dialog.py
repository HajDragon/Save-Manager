"""
Settings Dialog - Configuration UI for Telegram and backup settings.
"""

import customtkinter as ctk
from tkinter import messagebox, filedialog
from typing import Optional, Callable
import threading
import webbrowser

from utils.config_manager import ConfigManager
from core.telegram_client import TelegramClientSync, TELEGRAM_AVAILABLE


class SettingsDialog(ctk.CTkToplevel):
    """Settings configuration dialog."""
    
    def __init__(self, master, config_manager: ConfigManager):
        super().__init__(master)
        
        self.config = config_manager
        
        # Window setup
        self.title("Settings")
        self.geometry("550x600")
        self.resizable(False, False)
        
        # Make modal
        self.transient(master)
        self.grab_set()
        
        # Center on parent
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - 550) // 2
        y = master.winfo_rooty() + (master.winfo_height() - 600) // 2
        self.geometry(f"+{x}+{y}")
        
        self._create_widgets()
        self._load_settings()
    
    def _create_widgets(self):
        """Create settings widgets."""
        # Main container with tabs
        self.tabview = ctk.CTkTabview(self, width=510, height=540)
        self.tabview.pack(padx=20, pady=20, fill="both", expand=True)
        
        # Add tabs
        self.tabview.add("Telegram")
        self.tabview.add("Backup")
        self.tabview.add("Appearance")
        
        self._create_telegram_tab()
        self._create_backup_tab()
        self._create_appearance_tab()
    
    def _create_telegram_tab(self):
        """Create Telegram configuration tab."""
        tab = self.tabview.tab("Telegram")
        
        # Instructions
        info_frame = ctk.CTkFrame(tab, fg_color=("gray90", "gray20"), corner_radius=8)
        info_frame.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(
            info_frame,
            text="📱 Telegram Bot Setup",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=15, pady=(10, 5))
        
        instructions = """1. Open Telegram and search for @BotFather
2. Send /newbot and follow instructions
3. Copy the bot token and paste below
4. Start a chat with your bot
5. Get your Chat ID from @userinfobot"""
        
        ctk.CTkLabel(
            info_frame,
            text=instructions,
            font=ctk.CTkFont(size=12),
            justify="left"
        ).pack(anchor="w", padx=15, pady=(0, 10))
        
        help_btn = ctk.CTkButton(
            info_frame,
            text="Open @BotFather",
            width=140,
            height=28,
            fg_color="transparent",
            border_width=1,
            command=lambda: webbrowser.open("https://t.me/BotFather")
        )
        help_btn.pack(anchor="w", padx=15, pady=(0, 10))
        
        # Bot Token field
        ctk.CTkLabel(
            tab,
            text="Bot Token:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(10, 5))
        
        self.token_entry = ctk.CTkEntry(
            tab,
            placeholder_text="123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
            height=38,
            show="•"
        )
        self.token_entry.pack(fill="x", pady=(0, 5))
        
        # Show/hide token toggle
        self.show_token_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            tab,
            text="Show token",
            variable=self.show_token_var,
            command=self._toggle_token_visibility,
            height=24
        ).pack(anchor="w", pady=(0, 15))
        
        # Chat ID field
        ctk.CTkLabel(
            tab,
            text="Chat ID:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        
        self.chat_id_entry = ctk.CTkEntry(
            tab,
            placeholder_text="Your numeric chat ID",
            height=38
        )
        self.chat_id_entry.pack(fill="x", pady=(0, 15))
        
        # Connection status
        self.status_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.status_frame.pack(fill="x", pady=(0, 10))
        
        self.status_label = ctk.CTkLabel(
            self.status_frame,
            text="⚪ Not tested",
            font=ctk.CTkFont(size=12)
        )
        self.status_label.pack(side="left")
        
        # Test connection button
        self.test_btn = ctk.CTkButton(
            tab,
            text="Test Connection",
            height=36,
            command=self._test_connection
        )
        self.test_btn.pack(fill="x", pady=(0, 15))
        
        # Save button
        ctk.CTkButton(
            tab,
            text="Save Telegram Settings",
            height=40,
            command=self._save_telegram_settings
        ).pack(fill="x")
    
    def _create_backup_tab(self):
        """Create backup settings tab."""
        tab = self.tabview.tab("Backup")
        
        # Compression level
        ctk.CTkLabel(
            tab,
            text="Compression Level:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(10, 5))
        
        compression_frame = ctk.CTkFrame(tab, fg_color="transparent")
        compression_frame.pack(fill="x", pady=(0, 15))
        
        self.compression_var = ctk.IntVar(value=6)
        self.compression_slider = ctk.CTkSlider(
            compression_frame,
            from_=0,
            to=9,
            number_of_steps=9,
            variable=self.compression_var,
            command=self._update_compression_label
        )
        self.compression_slider.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.compression_label = ctk.CTkLabel(
            compression_frame,
            text="6 (Balanced)",
            width=100
        )
        self.compression_label.pack(side="right")
        
        # Backup directory
        ctk.CTkLabel(
            tab,
            text="Backup Directory:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        
        dir_frame = ctk.CTkFrame(tab, fg_color="transparent")
        dir_frame.pack(fill="x", pady=(0, 15))
        dir_frame.grid_columnconfigure(0, weight=1)
        
        self.backup_dir_entry = ctk.CTkEntry(dir_frame, height=38)
        self.backup_dir_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        ctk.CTkButton(
            dir_frame,
            text="Browse",
            width=80,
            height=38,
            command=self._browse_backup_dir
        ).grid(row=0, column=1)
        
        # Auto-backup settings
        ctk.CTkLabel(
            tab,
            text="Auto-Backup Schedule:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(10, 5))
        
        self.auto_backup_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            tab,
            text="Enable automatic backups",
            variable=self.auto_backup_var,
            command=self._toggle_auto_backup
        ).pack(anchor="w", pady=(0, 10))
        
        schedule_frame = ctk.CTkFrame(tab, fg_color="transparent")
        schedule_frame.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(schedule_frame, text="Interval:").pack(side="left", padx=(0, 10))
        
        self.interval_var = ctk.StringVar(value="daily")
        self.interval_menu = ctk.CTkOptionMenu(
            schedule_frame,
            values=["hourly", "daily", "weekly"],
            variable=self.interval_var,
            width=120
        )
        self.interval_menu.pack(side="left", padx=(0, 20))
        
        ctk.CTkLabel(schedule_frame, text="Time:").pack(side="left", padx=(0, 10))
        
        self.time_entry = ctk.CTkEntry(schedule_frame, width=80, placeholder_text="02:00")
        self.time_entry.pack(side="left")
        
        # History settings
        ctk.CTkLabel(
            tab,
            text="History Settings:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(15, 5))
        
        history_frame = ctk.CTkFrame(tab, fg_color="transparent")
        history_frame.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(history_frame, text="Max history entries:").pack(side="left", padx=(0, 10))
        
        self.history_entry = ctk.CTkEntry(history_frame, width=80, placeholder_text="50")
        self.history_entry.pack(side="left")
        
        # Save button
        ctk.CTkButton(
            tab,
            text="Save Backup Settings",
            height=40,
            command=self._save_backup_settings
        ).pack(fill="x", pady=(10, 0))
    
    def _create_appearance_tab(self):
        """Create appearance settings tab."""
        tab = self.tabview.tab("Appearance")
        
        # Theme selection
        ctk.CTkLabel(
            tab,
            text="Theme:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(10, 10))
        
        self.theme_var = ctk.StringVar(value="dark")
        
        theme_frame = ctk.CTkFrame(tab, fg_color="transparent")
        theme_frame.pack(fill="x", pady=(0, 20))
        
        ctk.CTkRadioButton(
            theme_frame,
            text="🌙 Dark",
            variable=self.theme_var,
            value="dark",
            command=self._change_theme
        ).pack(side="left", padx=(0, 20))
        
        ctk.CTkRadioButton(
            theme_frame,
            text="☀️ Light",
            variable=self.theme_var,
            value="light",
            command=self._change_theme
        ).pack(side="left", padx=(0, 20))
        
        ctk.CTkRadioButton(
            theme_frame,
            text="💻 System",
            variable=self.theme_var,
            value="system",
            command=self._change_theme
        ).pack(side="left")
        
        # Color theme
        ctk.CTkLabel(
            tab,
            text="Color Accent:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(10, 10))
        
        self.color_var = ctk.StringVar(value="blue")
        
        color_frame = ctk.CTkFrame(tab, fg_color="transparent")
        color_frame.pack(fill="x", pady=(0, 20))
        
        colors = [("🔵 Blue", "blue"), ("🟢 Green", "green"), ("🔴 Red", "dark-blue")]
        for text, value in colors:
            ctk.CTkRadioButton(
                color_frame,
                text=text,
                variable=self.color_var,
                value=value,
                command=self._change_color_theme
            ).pack(side="left", padx=(0, 15))
        
        # About section
        about_frame = ctk.CTkFrame(tab, fg_color=("gray90", "gray20"), corner_radius=8)
        about_frame.pack(fill="x", pady=(30, 0))
        
        ctk.CTkLabel(
            about_frame,
            text="☁️ Save Manager",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=(15, 5))
        
        ctk.CTkLabel(
            about_frame,
            text="Version 1.0.0",
            font=ctk.CTkFont(size=12),
            text_color=("gray50", "gray60")
        ).pack()
        
        ctk.CTkLabel(
            about_frame,
            text="Backup your files to Telegram with ease",
            font=ctk.CTkFont(size=12),
            text_color=("gray50", "gray60")
        ).pack(pady=(5, 15))
    
    def _load_settings(self):
        """Load current settings into UI."""
        # Telegram settings
        telegram_config = self.config.get_telegram_config()
        if telegram_config.get('bot_token'):
            self.token_entry.insert(0, telegram_config['bot_token'])
        if telegram_config.get('chat_id'):
            self.chat_id_entry.insert(0, telegram_config['chat_id'])
        
        # Backup settings
        backup_settings = self.config.get_backup_settings()
        self.compression_var.set(backup_settings.get('compression_level', 6))
        self._update_compression_label(self.compression_var.get())
        
        self.backup_dir_entry.insert(0, backup_settings.get('backup_directory', ''))
        
        self.auto_backup_var.set(backup_settings.get('auto_backup_enabled', False))
        self.interval_var.set(backup_settings.get('auto_backup_interval', 'daily'))
        self.time_entry.insert(0, backup_settings.get('auto_backup_time', '02:00'))
        self.history_entry.insert(0, str(backup_settings.get('max_history_entries', 50)))
        
        self._toggle_auto_backup()
        
        # Appearance settings
        self.theme_var.set(self.config.get_theme())
    
    def _toggle_token_visibility(self):
        """Toggle token visibility."""
        if self.show_token_var.get():
            self.token_entry.configure(show="")
        else:
            self.token_entry.configure(show="•")
    
    def _update_compression_label(self, value):
        """Update compression level label."""
        level = int(value)
        labels = {
            0: "0 (None)",
            1: "1 (Fastest)",
            2: "2",
            3: "3",
            4: "4",
            5: "5",
            6: "6 (Balanced)",
            7: "7",
            8: "8",
            9: "9 (Smallest)"
        }
        self.compression_label.configure(text=labels.get(level, str(level)))
    
    def _browse_backup_dir(self):
        """Browse for backup directory."""
        path = filedialog.askdirectory(title="Select Backup Directory")
        if path:
            self.backup_dir_entry.delete(0, "end")
            self.backup_dir_entry.insert(0, path)
    
    def _toggle_auto_backup(self):
        """Toggle auto-backup settings state."""
        enabled = self.auto_backup_var.get()
        state = "normal" if enabled else "disabled"
        self.interval_menu.configure(state=state)
        self.time_entry.configure(state=state)
    
    def _test_connection(self):
        """Test Telegram connection."""
        token = self.token_entry.get().strip()
        chat_id = self.chat_id_entry.get().strip()
        
        if not token or not chat_id:
            messagebox.showerror("Error", "Please enter both bot token and chat ID")
            return
        
        if not TELEGRAM_AVAILABLE:
            messagebox.showerror("Error", "python-telegram-bot package not installed")
            return
        
        self.status_label.configure(text="🟡 Testing...")
        self.test_btn.configure(state="disabled")
        
        def test_thread():
            try:
                client = TelegramClientSync(token, chat_id)
                success = client.verify_connection()
                
                if success:
                    self.after(0, lambda: self.status_label.configure(text="🟢 Connected successfully!"))
                    self.after(0, lambda: messagebox.showinfo("Success", "Connection test successful!"))
                else:
                    self.after(0, lambda: self.status_label.configure(text="🔴 Connection failed"))
                    self.after(0, lambda: messagebox.showerror("Error", "Could not connect to Telegram"))
            except Exception as e:
                self.after(0, lambda: self.status_label.configure(text="🔴 Error"))
                self.after(0, lambda: messagebox.showerror("Error", f"Connection error: {str(e)}"))
            finally:
                self.after(0, lambda: self.test_btn.configure(state="normal"))
        
        threading.Thread(target=test_thread, daemon=True).start()
    
    def _save_telegram_settings(self):
        """Save Telegram settings."""
        token = self.token_entry.get().strip()
        chat_id = self.chat_id_entry.get().strip()
        
        self.config.set_telegram_config(token, chat_id)
        messagebox.showinfo("Saved", "Telegram settings saved successfully!")
    
    def _save_backup_settings(self):
        """Save backup settings."""
        try:
            max_history = int(self.history_entry.get() or "50")
        except ValueError:
            max_history = 50
        
        self.config.set_backup_settings(
            compression_level=int(self.compression_var.get()),
            backup_directory=self.backup_dir_entry.get().strip(),
            auto_backup_enabled=self.auto_backup_var.get(),
            auto_backup_interval=self.interval_var.get(),
            auto_backup_time=self.time_entry.get().strip() or "02:00",
            max_history_entries=max_history
        )
        messagebox.showinfo("Saved", "Backup settings saved successfully!")
    
    def _change_theme(self):
        """Change application theme."""
        theme = self.theme_var.get()
        ctk.set_appearance_mode(theme)
        self.config.set_theme(theme)
    
    def _change_color_theme(self):
        """Change color accent theme."""
        color = self.color_var.get()
        ctk.set_default_color_theme(color)
