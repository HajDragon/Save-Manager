"""
Chat Recipients Manager - UI for managing multiple Telegram chat recipients.
"""

import customtkinter as ctk
from tkinter import messagebox
from typing import Callable, Optional

from utils.config_manager import ConfigManager, ChatRecipient


class AddChatDialog(ctk.CTkToplevel):
    """Dialog for adding or editing a chat recipient."""
    
    def __init__(
        self,
        master,
        existing: Optional[ChatRecipient] = None,
        on_save: Optional[Callable[[ChatRecipient], None]] = None
    ):
        super().__init__(master)
        
        self.existing = existing
        self.on_save = on_save
        self.result: Optional[ChatRecipient] = None
        
        # Window setup
        self.title("Edit Chat" if existing else "Add Chat Recipient")
        self.geometry("450x320")
        self.resizable(False, False)
        
        # Make modal
        self.transient(master)
        self.grab_set()
        
        # Center on parent
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - 450) // 2
        y = master.winfo_rooty() + (master.winfo_height() - 320) // 2
        self.geometry(f"+{x}+{y}")
        
        self._create_widgets()
        
        # Pre-fill if editing
        if existing:
            self.name_entry.insert(0, existing.name)
            self.chat_id_entry.insert(0, existing.chat_id)
    
    def _create_widgets(self):
        """Create dialog widgets."""
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Name field
        ctk.CTkLabel(
            container,
            text="Display Name:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        
        self.name_entry = ctk.CTkEntry(
            container,
            placeholder_text="e.g., John, Mom, Gaming Group",
            height=38
        )
        self.name_entry.pack(fill="x", pady=(0, 15))
        
        # Chat ID field
        ctk.CTkLabel(
            container,
            text="Chat ID:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        
        ctk.CTkLabel(
            container,
            text="Get from @userinfobot on Telegram",
            font=ctk.CTkFont(size=10),
            text_color=("gray50", "gray60")
        ).pack(anchor="w", pady=(0, 5))
        
        self.chat_id_entry = ctk.CTkEntry(
            container,
            placeholder_text="123456789 or -987654321",
            height=38
        )
        self.chat_id_entry.pack(fill="x", pady=(0, 20))
        
        # Buttons - Make save button prominent
        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.pack(fill="x")
        
        ctk.CTkButton(
            btn_frame,
            text="Cancel",
            width=120,
            height=40,
            fg_color="transparent",
            border_width=2,
            command=self.destroy
        ).pack(side="left")
        
        ctk.CTkButton(
            btn_frame,
            text="💾 Save Chat",
            width=180,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._save
        ).pack(side="right")
    
    def _save(self):
        """Save and close dialog."""
        name = self.name_entry.get().strip()
        chat_id = self.chat_id_entry.get().strip()
        
        if not name:
            messagebox.showerror("Error", "Please enter a display name")
            return
        
        if not chat_id:
            messagebox.showerror("Error", "Please enter a chat ID")
            return
        
        # Validate chat ID is numeric (can be negative for groups)
        try:
            int(chat_id)
        except ValueError:
            messagebox.showerror("Error", "Chat ID must be a number")
            return
        
        self.result = ChatRecipient(
            name=name,
            chat_id=chat_id,
            enabled=self.existing.enabled if self.existing else True
        )
        
        if self.on_save:
            self.on_save(self.result)
        
        self.destroy()


class ChatRecipientItem(ctk.CTkFrame):
    """Single chat recipient item in the list."""
    
    def __init__(
        self,
        master,
        recipient: ChatRecipient,
        on_toggle: Callable[[str], None],
        on_remove: Callable[[str], None],
        on_edit: Callable[[ChatRecipient], None],
        **kwargs
    ):
        super().__init__(master, **kwargs)
        
        self.recipient = recipient
        self.on_toggle = on_toggle
        self.on_remove = on_remove
        self.on_edit = on_edit
        
        self.configure(fg_color=("gray90", "gray17"), corner_radius=6)
        
        # Layout
        self.grid_columnconfigure(1, weight=1)
        
        # Checkbox
        self.checkbox_var = ctk.BooleanVar(value=recipient.enabled)
        self.checkbox = ctk.CTkCheckBox(
            self,
            text="",
            variable=self.checkbox_var,
            command=self._on_checkbox_change,
            width=24,
            checkbox_width=20,
            checkbox_height=20
        )
        self.checkbox.grid(row=0, column=0, padx=(10, 5), pady=10)
        
        # Info frame
        info_frame = ctk.CTkFrame(self, fg_color="transparent")
        info_frame.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        
        # Name
        self.name_label = ctk.CTkLabel(
            info_frame,
            text=f"👤 {recipient.name}",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w"
        )
        self.name_label.pack(anchor="w")
        
        # Chat ID
        chat_id_display = recipient.chat_id
        if len(chat_id_display) > 15:
            chat_id_display = chat_id_display[:12] + "..."
        
        self.chat_id_label = ctk.CTkLabel(
            info_frame,
            text=f"ID: {chat_id_display}",
            font=ctk.CTkFont(size=10),
            text_color=("gray50", "gray60"),
            anchor="w"
        )
        self.chat_id_label.pack(anchor="w")
        
        # Action buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=0, column=2, padx=10, pady=5)
        
        # Edit button
        ctk.CTkButton(
            btn_frame,
            text="✏️",
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=("gray80", "gray30"),
            command=self._on_edit
        ).pack(side="left", padx=2)
        
        # Remove button
        ctk.CTkButton(
            btn_frame,
            text="🗑️",
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=("#ffcccc", "#4a2020"),
            command=self._on_remove
        ).pack(side="left", padx=2)
        
        self._update_visual_state()
    
    def _update_visual_state(self):
        """Update visual appearance based on enabled state."""
        if self.checkbox_var.get():
            self.name_label.configure(text_color=("gray10", "gray90"))
        else:
            self.name_label.configure(text_color=("gray50", "gray60"))
    
    def _on_checkbox_change(self):
        """Handle checkbox state change."""
        self.on_toggle(self.recipient.chat_id)
        self._update_visual_state()
    
    def _on_edit(self):
        """Handle edit button click."""
        self.on_edit(self.recipient)
    
    def _on_remove(self):
        """Handle remove button click."""
        if messagebox.askyesno(
            "Remove Chat",
            f"Remove '{self.recipient.name}' from recipients?\n\nBackups will no longer be sent to this chat."
        ):
            self.on_remove(self.recipient.chat_id)


class ChatRecipientsManager(ctk.CTkFrame):
    """Manager for multiple Telegram chat recipients."""
    
    def __init__(self, master, config_manager: ConfigManager, **kwargs):
        super().__init__(master, **kwargs)
        
        self.config = config_manager
        self.configure(fg_color="transparent")
        
        # Migrate legacy chat ID if needed
        self.config.migrate_legacy_chat_id()
        
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(
            header,
            text="📱 Chat Recipients",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left")
        
        ctk.CTkButton(
            header,
            text="+ Add Chat",
            width=100,
            height=28,
            command=self._add_chat
        ).pack(side="right")
        
        # Info label
        ctk.CTkLabel(
            self,
            text="Backups will be sent to all enabled recipients",
            font=ctk.CTkFont(size=10),
            text_color=("gray50", "gray60")
        ).pack(anchor="w", pady=(0, 5))
        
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
        """Refresh chat recipients list."""
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        
        recipients = self.config.get_chat_recipients()
        
        if not recipients:
            ctk.CTkLabel(
                self.list_frame,
                text="No chat recipients added yet.\nAdd recipients to send backups to friends/family.",
                text_color=("gray50", "gray60"),
                font=ctk.CTkFont(size=11)
            ).pack(pady=20)
            return
        
        # Add recipient items
        for i, recipient in enumerate(recipients):
            item = ChatRecipientItem(
                self.list_frame,
                recipient=recipient,
                on_toggle=self._toggle_chat,
                on_remove=self._remove_chat,
                on_edit=self._edit_chat
            )
            item.pack(fill="x", pady=3, padx=5)
    
    def _add_chat(self):
        """Open add chat dialog."""
        dialog = AddChatDialog(
            self.winfo_toplevel(),
            on_save=self._on_chat_added
        )
        dialog.wait_window()
    
    def _on_chat_added(self, recipient: ChatRecipient):
        """Handle new chat recipient added."""
        self.config.add_chat_recipient(recipient)
        self.refresh()
    
    def _toggle_chat(self, chat_id: str):
        """Toggle chat enabled state."""
        self.config.toggle_chat_recipient(chat_id)
    
    def _remove_chat(self, chat_id: str):
        """Remove chat recipient."""
        self.config.remove_chat_recipient(chat_id)
        self.refresh()
    
    def _edit_chat(self, recipient: ChatRecipient):
        """Open edit chat dialog."""
        dialog = AddChatDialog(
            self.winfo_toplevel(),
            existing=recipient,
            on_save=lambda r: self._on_chat_edited(recipient.chat_id, r)
        )
        dialog.wait_window()
    
    def _on_chat_edited(self, old_chat_id: str, new_recipient: ChatRecipient):
        """Handle chat recipient edited."""
        self.config.remove_chat_recipient(old_chat_id)
        self.config.add_chat_recipient(new_recipient)
        self.refresh()
