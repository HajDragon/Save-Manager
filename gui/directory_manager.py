"""
Directory Manager Frame - UI component for managing tracked directories.
"""

import os
import customtkinter as ctk
from tkinter import filedialog, messagebox
from typing import Callable, Optional, List

from utils.config_manager import ConfigManager, DirectoryConfig
from core.file_processor import FileProcessor


class DirectoryItem(ctk.CTkFrame):
    """Single directory item in the list."""
    
    def __init__(
        self,
        master,
        directory: DirectoryConfig,
        on_toggle: Callable[[str], None],
        on_remove: Callable[[str], None],
        on_edit: Callable[[DirectoryConfig], None],
        **kwargs
    ):
        super().__init__(master, **kwargs)
        
        self.directory = directory
        self.on_toggle = on_toggle
        self.on_remove = on_remove
        self.on_edit = on_edit
        
        self.configure(fg_color=("gray90", "gray17"), corner_radius=8)
        
        # Layout
        self.grid_columnconfigure(1, weight=1)
        
        # Checkbox for enable/disable
        self.checkbox_var = ctk.BooleanVar(value=directory.enabled)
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
        info_frame.grid_columnconfigure(0, weight=1)
        
        # Name label
        self.name_label = ctk.CTkLabel(
            info_frame,
            text=directory.name,
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w"
        )
        self.name_label.grid(row=0, column=0, sticky="w")
        
        # Path label
        self.path_label = ctk.CTkLabel(
            info_frame,
            text=self._truncate_path(directory.path),
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60"),
            anchor="w"
        )
        self.path_label.grid(row=1, column=0, sticky="w")
        
        # Size/status label
        self._update_size_label(info_frame)
        
        # Action buttons frame
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=0, column=2, padx=10, pady=5)
        
        # Edit button
        self.edit_btn = ctk.CTkButton(
            btn_frame,
            text="✏️",
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=("gray80", "gray30"),
            command=self._on_edit
        )
        self.edit_btn.pack(side="left", padx=2)
        
        # Open folder button
        self.open_btn = ctk.CTkButton(
            btn_frame,
            text="📂",
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=("gray80", "gray30"),
            command=self._open_folder
        )
        self.open_btn.pack(side="left", padx=2)
        
        # Remove button
        self.remove_btn = ctk.CTkButton(
            btn_frame,
            text="🗑️",
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=("#ffcccc", "#4a2020"),
            command=self._on_remove
        )
        self.remove_btn.pack(side="left", padx=2)
        
        # Update visual state based on enabled
        self._update_visual_state()
    
    def _truncate_path(self, path: str, max_length: int = 50) -> str:
        """Truncate long paths with ellipsis."""
        if len(path) <= max_length:
            return path
        return "..." + path[-(max_length - 3):]
    
    def _update_size_label(self, parent):
        """Update directory size label."""
        size_text = "Calculating..."
        
        if os.path.exists(self.directory.path):
            try:
                processor = FileProcessor()
                processor.set_exclude_patterns(self.directory.exclude_patterns)
                files = processor.get_files_in_directory(self.directory.path)
                total_size = sum(os.path.getsize(f) for f in files)
                size_text = f"{len(files)} files • {FileProcessor.format_size(total_size)}"
            except:
                size_text = "Error reading directory"
        else:
            size_text = "⚠️ Directory not found"
        
        self.size_label = ctk.CTkLabel(
            parent,
            text=size_text,
            font=ctk.CTkFont(size=10),
            text_color=("gray40", "gray50"),
            anchor="w"
        )
        self.size_label.grid(row=2, column=0, sticky="w")
    
    def _update_visual_state(self):
        """Update visual appearance based on enabled state."""
        if self.checkbox_var.get():
            self.name_label.configure(text_color=("gray10", "gray90"))
        else:
            self.name_label.configure(text_color=("gray50", "gray60"))
    
    def _on_checkbox_change(self):
        """Handle checkbox state change."""
        self.on_toggle(self.directory.path)
        self._update_visual_state()
    
    def _on_edit(self):
        """Handle edit button click."""
        self.on_edit(self.directory)
    
    def _on_remove(self):
        """Handle remove button click."""
        if messagebox.askyesno(
            "Remove Directory",
            f"Remove '{self.directory.name}' from tracking?\n\nThis won't delete any files."
        ):
            self.on_remove(self.directory.path)
    
    def _open_folder(self):
        """Open directory in file explorer."""
        if os.path.exists(self.directory.path):
            os.startfile(self.directory.path)
        else:
            messagebox.showerror("Error", "Directory not found")


class AddDirectoryDialog(ctk.CTkToplevel):
    """Dialog for adding or editing a directory."""
    
    def __init__(
        self,
        master,
        existing: Optional[DirectoryConfig] = None,
        on_save: Optional[Callable[[DirectoryConfig], None]] = None
    ):
        super().__init__(master)
        
        self.existing = existing
        self.on_save = on_save
        self.result: Optional[DirectoryConfig] = None
        
        # Window setup
        self.title("Edit Directory" if existing else "Add Directory")
        self.geometry("500x400")
        self.resizable(False, False)
        
        # Make modal
        self.transient(master)
        self.grab_set()
        
        # Center on parent
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - 500) // 2
        y = master.winfo_rooty() + (master.winfo_height() - 400) // 2
        self.geometry(f"+{x}+{y}")
        
        self._create_widgets()
        
        # Pre-fill if editing
        if existing:
            self.name_entry.insert(0, existing.name)
            self.path_entry.insert(0, existing.path)
            self.exclude_text.insert("1.0", "\n".join(existing.exclude_patterns))
    
    def _create_widgets(self):
        """Create dialog widgets."""
        # Main container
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
            placeholder_text="e.g., Game Saves, Documents",
            height=38
        )
        self.name_entry.pack(fill="x", pady=(0, 15))
        
        # Path field
        ctk.CTkLabel(
            container,
            text="Directory Path:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        
        path_frame = ctk.CTkFrame(container, fg_color="transparent")
        path_frame.pack(fill="x", pady=(0, 15))
        path_frame.grid_columnconfigure(0, weight=1)
        
        self.path_entry = ctk.CTkEntry(
            path_frame,
            placeholder_text="C:\\Users\\...",
            height=38
        )
        self.path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        browse_btn = ctk.CTkButton(
            path_frame,
            text="Browse",
            width=80,
            height=38,
            command=self._browse_folder
        )
        browse_btn.grid(row=0, column=1)
        
        # Exclude patterns
        ctk.CTkLabel(
            container,
            text="Exclude Patterns (one per line):",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        
        ctk.CTkLabel(
            container,
            text="Example: *.tmp, *.log, __pycache__",
            font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60")
        ).pack(anchor="w", pady=(0, 5))
        
        self.exclude_text = ctk.CTkTextbox(container, height=80)
        self.exclude_text.pack(fill="x", pady=(0, 20))
        
        # Insert default patterns
        if not self.existing:
            defaults = ["*.tmp", "*.temp", "*.cache", "*.log", "Thumbs.db"]
            self.exclude_text.insert("1.0", "\n".join(defaults))
        
        # Buttons
        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.pack(fill="x")
        
        ctk.CTkButton(
            btn_frame,
            text="Cancel",
            width=100,
            fg_color="transparent",
            border_width=1,
            command=self.destroy
        ).pack(side="right", padx=(10, 0))
        
        ctk.CTkButton(
            btn_frame,
            text="Save",
            width=100,
            command=self._save
        ).pack(side="right")
    
    def _browse_folder(self):
        """Open folder browser dialog."""
        path = filedialog.askdirectory(title="Select Directory")
        if path:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, path)
            
            # Auto-fill name if empty
            if not self.name_entry.get():
                self.name_entry.insert(0, os.path.basename(path))
    
    def _save(self):
        """Save and close dialog."""
        name = self.name_entry.get().strip()
        path = self.path_entry.get().strip()
        
        if not name:
            messagebox.showerror("Error", "Please enter a display name")
            return
        
        if not path:
            messagebox.showerror("Error", "Please select a directory")
            return
        
        if not os.path.exists(path):
            if not messagebox.askyesno(
                "Directory Not Found",
                "The directory doesn't exist. Add anyway?"
            ):
                return
        
        # Parse exclude patterns
        exclude_text = self.exclude_text.get("1.0", "end").strip()
        exclude_patterns = [p.strip() for p in exclude_text.split("\n") if p.strip()]
        
        self.result = DirectoryConfig(
            path=path,
            name=name,
            enabled=self.existing.enabled if self.existing else True,
            exclude_patterns=exclude_patterns,
            last_backup=self.existing.last_backup if self.existing else None
        )
        
        if self.on_save:
            self.on_save(self.result)
        
        self.destroy()


class DirectoryManagerFrame(ctk.CTkFrame):
    """Main frame for managing directories."""
    
    def __init__(self, master, config_manager: ConfigManager, **kwargs):
        super().__init__(master, **kwargs)
        
        self.config = config_manager
        
        self.configure(fg_color="transparent")
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        self._create_header()
        self._create_directory_list()
        self._refresh_directories()
    
    def _create_header(self):
        """Create header with title and add button."""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            header,
            text="📁 Tracked Directories",
            font=ctk.CTkFont(size=18, weight="bold")
        ).grid(row=0, column=0, sticky="w")
        
        self.add_btn = ctk.CTkButton(
            header,
            text="+ Add Directory",
            width=140,
            height=32,
            command=self._add_directory
        )
        self.add_btn.grid(row=0, column=1)
    
    def _create_directory_list(self):
        """Create scrollable directory list."""
        # Container frame
        list_container = ctk.CTkFrame(self, fg_color=("gray95", "gray13"), corner_radius=10)
        list_container.grid(row=1, column=0, sticky="nsew")
        list_container.grid_rowconfigure(0, weight=1)
        list_container.grid_columnconfigure(0, weight=1)
        
        # Scrollable frame
        self.scroll_frame = ctk.CTkScrollableFrame(
            list_container,
            fg_color="transparent"
        )
        self.scroll_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.scroll_frame.grid_columnconfigure(0, weight=1)
        
        # Empty state label
        self.empty_label = ctk.CTkLabel(
            self.scroll_frame,
            text="No directories added yet.\nClick '+ Add Directory' to get started.",
            font=ctk.CTkFont(size=13),
            text_color=("gray50", "gray60")
        )
    
    def _refresh_directories(self):
        """Refresh the directory list."""
        # Clear existing items
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        
        directories = self.config.get_directories()
        
        if not directories:
            self.empty_label = ctk.CTkLabel(
                self.scroll_frame,
                text="No directories added yet.\nClick '+ Add Directory' to get started.",
                font=ctk.CTkFont(size=13),
                text_color=("gray50", "gray60")
            )
            self.empty_label.grid(row=0, column=0, pady=50)
            return
        
        # Add directory items
        for i, directory in enumerate(directories):
            item = DirectoryItem(
                self.scroll_frame,
                directory=directory,
                on_toggle=self._toggle_directory,
                on_remove=self._remove_directory,
                on_edit=self._edit_directory
            )
            item.grid(row=i, column=0, sticky="ew", pady=3)
    
    def _add_directory(self):
        """Open add directory dialog."""
        dialog = AddDirectoryDialog(
            self.winfo_toplevel(),
            on_save=self._on_directory_added
        )
        dialog.wait_window()
    
    def _on_directory_added(self, directory: DirectoryConfig):
        """Handle new directory added."""
        self.config.add_directory(directory)
        self._refresh_directories()
    
    def _toggle_directory(self, path: str):
        """Toggle directory enabled state."""
        self.config.toggle_directory(path)
    
    def _remove_directory(self, path: str):
        """Remove directory from tracking."""
        self.config.remove_directory(path)
        self._refresh_directories()
    
    def _edit_directory(self, directory: DirectoryConfig):
        """Open edit directory dialog."""
        dialog = AddDirectoryDialog(
            self.winfo_toplevel(),
            existing=directory,
            on_save=lambda d: self._on_directory_edited(directory.path, d)
        )
        dialog.wait_window()
    
    def _on_directory_edited(self, old_path: str, new_dir: DirectoryConfig):
        """Handle directory edited."""
        self.config.remove_directory(old_path)
        self.config.add_directory(new_dir)
        self._refresh_directories()
    
    def get_selected_directories(self) -> List[DirectoryConfig]:
        """Get all enabled directories."""
        return [d for d in self.config.get_directories() if d.enabled]
    
    def refresh(self):
        """Public method to refresh the list."""
        self._refresh_directories()
