"""
Modern GUI for File System Simulator using CustomTkinter.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox
from typing import Optional, Callable, Tuple, List, Dict
import os
from PIL import Image, ImageTk

# Set theme
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class FileSystemGUI:
    """Main GUI class for File System Simulator"""
    
    def __init__(self, controller):
        self.controller = controller
        self.current_path = "/"
        self.selected_block = None
        self.selected_file = None
        self.selected_frame = None 
        self.view_mode = "grid" 
        self.icons = {}         
        self.grid_icons = {}    
        self.grid_widgets = {}
        
        # Move state
        self.move_source = None 
        self.is_moving = False
        
        # Block type colors
        self.block_colors = {
            0: "#f0f0f0",  # Free
            1: "#e74c3c",  # Superblock
            2: "#f1c40f",  # Bitmap
            3: "#3498db",  # Inode Table
            4: "#2ecc71",  # File Data
            5: "#9b59b6",  # Directory
        }
        
        # Create main window
        self.window = ctk.CTk()
        self.window.title("File System Simulator")
        self.window.geometry("1400x900")
        
        self._load_icons()
        
        try:
            self.window.iconbitmap("icon.ico")
        except:
            pass
        
        self._create_widgets()
        self._create_layout()
        
        self.window.protocol("WM_DELETE_WINDOW", self._on_closing)
    
    def _load_icons(self):
        """Load and resize icons for both treeview and grid view"""
        icon_dir = os.path.join(os.path.dirname(__file__), "icons")
        try:
            folder_path = os.path.join(icon_dir, "folder.png")
            file_path = os.path.join(icon_dir, "file.png")
            
            if os.path.exists(folder_path):
                img = Image.open(folder_path)
                self.icons['folder'] = ImageTk.PhotoImage(img.resize((18, 18), Image.Resampling.LANCZOS))
                self.grid_icons['folder'] = ctk.CTkImage(light_image=img, dark_image=img, size=(64, 64))
                
            if os.path.exists(file_path):
                img = Image.open(file_path)
                self.icons['file'] = ImageTk.PhotoImage(img.resize((18, 18), Image.Resampling.LANCZOS))
                self.grid_icons['file'] = ctk.CTkImage(light_image=img, dark_image=img, size=(64, 64))
        except Exception as e:
            print(f"Error loading icons: {e}")

    def _create_widgets(self):
        """Create all GUI widgets"""
        
        # ===== Top Bar =====
        self.top_frame = ctk.CTkFrame(self.window, height=50)
        self.format_btn = ctk.CTkButton(self.top_frame, text="Format Disk", command=self._on_format, fg_color="#c0392b", hover_color="#e74c3c")
        self.mount_btn = ctk.CTkButton(self.top_frame, text="Mount Disk", command=self._on_mount, fg_color="#27ae60", hover_color="#2ecc71")
        self.path_label = ctk.CTkLabel(self.top_frame, text="Path: /", font=ctk.CTkFont(size=14, weight="bold"))
        self.status_label = ctk.CTkLabel(self.top_frame, text="Not Mounted", font=ctk.CTkFont(size=12), text_color="#e74c3c")
        
        # ===== Left Panel - File Operations =====
        self.left_frame = ctk.CTkFrame(self.window, width=250)
        self.ops_label = ctk.CTkLabel(self.left_frame, text="File Operations", font=ctk.CTkFont(size=18, weight="bold"))
        self.name_label = ctk.CTkLabel(self.left_frame, text="Name:", font=ctk.CTkFont(size=14))
        self.name_entry = ctk.CTkEntry(self.left_frame, placeholder_text="Enter name...", font=ctk.CTkFont(size=14))
        self.create_file_btn = ctk.CTkButton(self.left_frame, text="📄 Create File", command=self._on_create_file, fg_color="#2980b9", hover_color="#3498db")
        self.create_folder_btn = ctk.CTkButton(self.left_frame, text="📁 Create Folder", command=self._on_create_folder, fg_color="#8e44ad", hover_color="#9b59b6")
        self.delete_btn = ctk.CTkButton(self.left_frame, text="🗑️ Delete", command=self._on_delete, fg_color="#c0392b", hover_color="#e74c3c")
        self.rename_btn = ctk.CTkButton(self.left_frame, text="✏️ Rename", command=self._on_rename, fg_color="#e67e22", hover_color="#d35400")
        self.move_btn = ctk.CTkButton(self.left_frame, text="🚚 Move To...", command=self._on_move, fg_color="#34495e", hover_color="#2c3e50")
        self.refresh_btn = ctk.CTkButton(self.left_frame, text="🔄 Refresh", command=self._on_refresh, fg_color="#7f8c8d", hover_color="#95a5a6")
        self.sep = ctk.CTkFrame(self.left_frame, height=2)
        self.write_btn = ctk.CTkButton(self.left_frame, text="✏️ Write to File", command=self._on_write_file, fg_color="#27ae60", hover_color="#2ecc71")
        self.read_btn = ctk.CTkButton(self.left_frame, text="📖 Read File", command=self._on_read_file, fg_color="#e67e22", hover_color="#f39c12")
        
        # ===== Center Panel - Folder Contents =====
        self.center_frame = ctk.CTkFrame(self.window)
        self.tree_label = ctk.CTkLabel(self.center_frame, text="Folder Contents", font=ctk.CTkFont(size=18, weight="bold"))
        
        self.control_bar = ctk.CTkFrame(self.center_frame, fg_color="transparent")
        self.nav_frame = ctk.CTkFrame(self.control_bar, fg_color="transparent")
        self.up_btn = ctk.CTkButton(self.nav_frame, text=" ⬆️ Up ", command=self._on_navigate_up, width=90, height=32, fg_color="#3498db", hover_color="#2980b9")
        self.root_btn = ctk.CTkButton(self.nav_frame, text=" 🏠 Root ", command=self._on_navigate_root, width=90, height=32, fg_color="#3498db", hover_color="#2980b9")
        self.up_btn.pack(side="left", padx=5)
        self.root_btn.pack(side="left", padx=5)
        
        self.view_toggle_frame = ctk.CTkFrame(self.control_bar, fg_color="transparent")
        self.list_view_btn = ctk.CTkButton(self.view_toggle_frame, text=" 📋 List ", width=80, height=30, command=lambda: self._set_view_mode("list"), fg_color="transparent", text_color="black")
        self.grid_view_btn = ctk.CTkButton(self.view_toggle_frame, text=" 🖼️ Grid ", width=80, height=30, command=lambda: self._set_view_mode("grid"), fg_color="#34495e", text_color="white")
        self.list_view_btn.pack(side="left", padx=2)
        self.grid_view_btn.pack(side="left", padx=2)
        
        self.tree_frame = ctk.CTkFrame(self.center_frame)
        self._setup_treeview()
        self.grid_frame = ctk.CTkScrollableFrame(self.center_frame, fg_color="#f9f9f9")
        
        self.move_toolbar = ctk.CTkFrame(self.center_frame, height=60, fg_color="#3498db")
        self.move_info_label = ctk.CTkLabel(self.move_toolbar, text="Moving item...", text_color="white", font=ctk.CTkFont(weight="bold", size=14))
        self.move_here_btn = ctk.CTkButton(self.move_toolbar, text=" ✅ Move Here ", command=self._on_move_here, fg_color="#27ae60", hover_color="#2ecc71", width=140, height=40, font=ctk.CTkFont(weight="bold"))
        self.cancel_move_btn = ctk.CTkButton(self.move_toolbar, text=" ❌ Cancel ", command=self._on_cancel_move, fg_color="#e74c3c", hover_color="#c0392b", width=120, height=40, font=ctk.CTkFont(weight="bold"))
        self.move_info_label.pack(side="left", padx=20)
        self.cancel_move_btn.pack(side="right", padx=15)
        self.move_here_btn.pack(side="right", padx=15)
        
        # ===== Right Panel - Blocks & Inspector (Now Scrollable) =====
        self.right_frame = ctk.CTkScrollableFrame(self.window, width=400, fg_color="#eeeeee", label_text=" INSPECTOR ")
        self._create_right_panel_widgets()

    def _setup_treeview(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#ffffff", foreground="#333333", fieldbackground="#ffffff", rowheight=40, font=("Segoe UI", 12))
        style.configure("Treeview.Heading", background="#eeeeee", foreground="#333333", relief="flat", font=("Segoe UI", 12, "bold"))
        style.map("Treeview", background=[("selected", "#3498db")], foreground=[("selected", "white")])
        self.tree = ttk.Treeview(self.tree_frame, columns=("type", "size", "inode"), show="tree headings")
        self.tree.heading("#0", text="Name", anchor="w"); self.tree.heading("type", text="Type", anchor="w"); self.tree.heading("size", text="Size", anchor="w"); self.tree.heading("inode", text="Inode", anchor="w")
        self.tree.column("#0", width=250, anchor="w"); self.tree.column("type", width=120, anchor="w"); self.tree.column("size", width=100, anchor="w"); self.tree.column("inode", width=80, anchor="w")
        self.tree_scroll = ctk.CTkScrollbar(self.tree_frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.tree_scroll.set)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select); self.tree.bind("<Double-1>", self._on_tree_double_click)

    def _create_right_panel_widgets(self):
        self.grid_label = ctk.CTkLabel(self.right_frame, text="Disk Blocks", font=ctk.CTkFont(size=16, weight="bold"))
        self.stats_text = ctk.CTkLabel(self.right_frame, text="", font=ctk.CTkFont(size=12))
        self.legend_frame = ctk.CTkFrame(self.right_frame)
        self._create_legend()
        self.canvas_frame = ctk.CTkFrame(self.right_frame)
        self.block_canvas = ctk.CTkCanvas(self.canvas_frame, width=380, height=450, bg="#f0f0f0", highlightthickness=0)
        self.block_canvas.bind("<Button-1>", self._on_canvas_click)
        self.block_canvas.bind("<MouseWheel>", self._on_mouse_wheel)
        self.inspector_label = ctk.CTkLabel(self.right_frame, text="Block Inspector", font=ctk.CTkFont(size=16, weight="bold"))
        self.inspector_text = ctk.CTkTextbox(self.right_frame, height=220, font=ctk.CTkFont(size=13))
        self.inspector_text.insert("1.0", "Click on any block in the grid above to see its internal data.")
        self.inspector_text.configure(state="disabled")
        
        self.inode_label = ctk.CTkLabel(self.right_frame, text="Inode Information", font=ctk.CTkFont(size=16, weight="bold"))
        self.inode_text = ctk.CTkTextbox(self.right_frame, height=220, font=ctk.CTkFont(size=13))
        self.inode_text.insert("1.0", "Select a file or folder from the main list to see its OS metadata (Inode).")
        self.inode_text.configure(state="disabled")

    def _create_legend(self):
        legend_items = [("Superblock", "#e74c3c"), ("Bitmap", "#f1c40f"), ("Inode Table", "#3498db"), ("Directory", "#9b59b6"), ("File Data", "#2ecc71"), ("Free", "#dddddd")]
        for i, (label, color) in enumerate(legend_items):
            row, col = i // 3, i % 3
            ctk.CTkFrame(self.legend_frame, width=15, height=15, fg_color=color).grid(row=row, column=col*2, padx=2, pady=2)
            ctk.CTkLabel(self.legend_frame, text=label, font=ctk.CTkFont(size=10)).grid(row=row, column=col*2+1, padx=(2, 10), pady=2, sticky="w")

    def _create_layout(self):
        self.top_frame.pack(side="top", fill="x", padx=10, pady=10)
        self.format_btn.pack(side="left", padx=5); self.mount_btn.pack(side="left", padx=5)
        self.path_label.pack(side="left", padx=20); self.status_label.pack(side="right", padx=20)
        self.left_frame.pack(side="left", fill="y", padx=(10, 5), pady=10); self.left_frame.pack_propagate(False)
        self.ops_label.pack(pady=(10, 5)); self.name_label.pack(anchor="w", padx=10); self.name_entry.pack(fill="x", padx=10, pady=(0, 10))
        for btn in [self.create_file_btn, self.create_folder_btn, self.delete_btn, self.rename_btn, self.move_btn, self.refresh_btn]: btn.pack(fill="x", padx=10, pady=2)
        self.sep.pack(fill="x", padx=10, pady=10); self.write_btn.pack(fill="x", padx=10, pady=2); self.read_btn.pack(fill="x", padx=10, pady=2)
        self.center_frame.pack(side="left", fill="both", expand=True, padx=5, pady=10)
        self.tree_label.pack(pady=(10, 5)); self.control_bar.pack(fill="x", padx=10, pady=5)
        self.nav_frame.pack(side="left"); self.view_toggle_frame.pack(side="right")
        self.grid_frame.pack(fill="both", expand=True, padx=10, pady=5)
        self.right_frame.pack(side="right", fill="y", padx=(5, 10), pady=10)
        for w in [self.grid_label, self.stats_text, self.legend_frame, self.canvas_frame, self.inspector_label, self.inspector_text, self.inode_label, self.inode_text]: w.pack(fill="x", padx=10, pady=5)
        self.block_canvas.pack(fill="both", expand=True)

    def _set_view_mode(self, mode: str):
        if self.view_mode == mode: return
        self.view_mode = mode
        if mode == "list":
            self.list_view_btn.configure(fg_color="#34495e", text_color="white"); self.grid_view_btn.configure(fg_color="transparent", text_color="black")
            self.grid_frame.pack_forget(); self.tree_frame.pack(fill="both", expand=True, padx=10, pady=5); self.tree.pack(side="left", fill="both", expand=True); self.tree_scroll.pack(side="right", fill="y")
        else:
            self.list_view_btn.configure(fg_color="transparent", text_color="black"); self.grid_view_btn.configure(fg_color="#34495e", text_color="white")
            self.tree_frame.pack_forget(); self.grid_frame.pack(fill="both", expand=True, padx=10, pady=5)
        self._refresh_tree()

    def _refresh_tree(self):
        for item in self.tree.get_children(): self.tree.delete(item)
        for widget in self.grid_frame.winfo_children(): widget.destroy()
        self.grid_widgets = {}
        if not self.controller.is_mounted(): return
        files = self.controller.list_directory(self.current_path)
        if self.view_mode == "list":
            for file in files:
                icon_img = self.icons.get('file' if file['type'] == 1 else 'folder', None)
                self.tree.insert("", "end", text=file['name'], values=(self.controller.get_file_type_name(file['type']), str(file['size']) if file['type'] == 1 else "-", str(file['inode_num'])), image=icon_img)
        else:
            cols = 6
            for c in range(cols): self.grid_frame.grid_columnconfigure(c, weight=1, uniform="folder_grid")
            for i, file in enumerate(files):
                is_selected = self.selected_file and self.selected_file['inode_num'] == file['inode_num']
                is_move_src = self.move_source and self.move_source['path'] == self.current_path and self.move_source['name'] == file['name']
                bw = 2 if (is_selected or is_move_src) else 0
                bc = "#e74c3c" if is_move_src else ("#3498db" if is_selected else None)
                bg = "#ffebee" if is_move_src else ("#e1f5fe" if is_selected else "transparent")
                item_f = ctk.CTkFrame(self.grid_frame, fg_color=bg, border_width=bw, border_color=bc, cursor="hand2")
                item_f.grid(row=i//cols, column=i%cols, padx=15, pady=15); self.grid_widgets[file['inode_num']] = item_f
                l_icon = self.grid_icons.get('file' if file['type'] == 1 else 'folder', None)
                i_lbl = ctk.CTkLabel(item_f, image=l_icon, text=""); i_lbl.pack(padx=10, pady=(10, 0))
                n_lbl = ctk.CTkLabel(item_f, text=file['name'], font=ctk.CTkFont(size=13, weight="bold"), wraplength=100); n_lbl.pack(pady=5)
                for w in [item_f, i_lbl, n_lbl]:
                    w.bind("<Button-1>", lambda e, f=file: self._on_grid_item_click(f))
                    w.bind("<Double-1>", lambda e, f=file: self._on_grid_item_double_click(f))

    def _on_grid_item_click(self, file):
        if self.selected_file and self.selected_file['inode_num'] in self.grid_widgets:
            prev_f = self.grid_widgets[self.selected_file['inode_num']]
            is_prev_move = self.move_source and self.move_source['path'] == self.current_path and self.move_source['name'] == self.selected_file['name']
            if is_prev_move: prev_f.configure(fg_color="#ffebee", border_width=2, border_color="#e74c3c")
            else: prev_f.configure(fg_color="transparent", border_width=0)
        self.selected_file = file
        if file['inode_num'] in self.grid_widgets:
            new_f = self.grid_widgets[file['inode_num']]
            is_move = self.move_source and self.move_source['path'] == self.current_path and self.move_source['name'] == file['name']
            if is_move: new_f.configure(fg_color="#ffebee", border_width=2, border_color="#e74c3c")
            else: new_f.configure(fg_color="#e1f5fe", border_width=2, border_color="#3498db")
        self._update_inode_info(file['inode_num'])

    def _on_grid_item_double_click(self, file):
        if file['type'] == 2:
            name = file['name'].strip(); self.current_path = (f"/{name}/" if self.current_path == "/" else f"{self.current_path}{name}/")
            self._update_status(); self._refresh_tree()
        else: self._on_read_file()

    def _on_tree_select(self, event):
        sel = self.tree.selection()
        if not sel: return
        item = self.tree.item(sel[0]); inode_num = int(item['values'][2])
        self.selected_file = {'name': item['text'].strip(), 'inode_num': inode_num, 'type': 1 if item['values'][0] == "File" else 2}
        self._update_inode_info(inode_num)

    def _on_tree_double_click(self, event):
        sel = self.tree.selection()
        if not sel: return
        item = self.tree.item(sel[0])
        if item['values'][0] == "Directory":
            name = item['text'].strip(); self.current_path = (f"/{name}/" if self.current_path == "/" else f"{self.current_path}{name}/")
            self._update_status(); self._refresh_tree()

    def _on_navigate_up(self):
        if self.current_path != "/":
            parts = [p for p in self.current_path.split("/") if p]
            if parts: parts.pop(); self.current_path = "/" + "/".join(parts) + ("/" if parts else "")
            else: self.current_path = "/"
            self._update_status(); self._refresh_tree()

    def _on_navigate_root(self): self.current_path = "/"; self._update_status(); self._refresh_tree()

    def _on_move(self):
        if not self.selected_file: messagebox.showwarning("Warning", "Select an item to move"); return
        self.is_moving = True; self.move_source = {"path": self.current_path, "name": self.selected_file['name']}
        self.move_toolbar.pack(side="bottom", fill="x", pady=10); self.move_info_label.configure(text=f"Moving: {self.selected_file['name']}"); self._refresh_tree()

    def _on_move_here(self):
        if not self.move_source: return
        success, error = self.controller.move(self.move_source['path'], self.move_source['name'].strip(), self.current_path)
        if success: self._on_cancel_move(); self._refresh_tree(); self._draw_blocks()
        else: messagebox.showerror("Error", error)

    def _on_cancel_move(self): self.is_moving = False; self.move_source = None; self.move_toolbar.pack_forget(); self._refresh_tree()

    def _on_write_file(self):
        if not self.selected_file or self.selected_file['type'] != 1: messagebox.showwarning("Warning", "Select a file to write to"); return
        self._open_io_modal("write", self.selected_file['name'])

    def _on_read_file(self):
        if not self.selected_file or self.selected_file['type'] != 1: messagebox.showwarning("Warning", "Select a file to read"); return
        content, _ = self.controller.read_file(self.current_path, self.selected_file['name'].strip()); self._open_io_modal("read", self.selected_file['name'], content or "")

    def _open_io_modal(self, mode, filename, content=""):
        modal = ctk.CTkToplevel(self.window); modal.title(f"{'Write' if mode == 'write' else 'Read'} - {filename}"); modal.geometry("600x450"); modal.attributes("-topmost", True); modal.grab_set()
        ctk.CTkLabel(modal, text=f"File: {filename}", font=ctk.CTkFont(weight="bold")).pack(pady=10)
        txt = ctk.CTkTextbox(modal, height=300); txt.pack(fill="both", expand=True, padx=20, pady=10)
        filename_clean = filename.strip()
        if mode == "read": txt.insert("1.0", content); txt.configure(state="disabled"); ctk.CTkButton(modal, text="Close", command=modal.destroy).pack(pady=15)
        else:
            prev_content, _ = self.controller.read_file(self.current_path, filename_clean); txt.insert("1.0", prev_content or "")
            def save():
                if self.controller.write_file(self.current_path, filename_clean, txt.get("1.0", "end-1c"))[0]:
                    modal.destroy(); self._draw_blocks(); messagebox.showinfo("Success", "Saved!")
                else: messagebox.showerror("Error", "Write failed")
            ctk.CTkButton(modal, text="Save & Close", command=save, fg_color="#27ae60").pack(pady=15)

    def _on_format(self):
        if messagebox.askyesno("Format", "Erase all data?"):
            if self.controller.format(): self.current_path = "/"; self._update_status(); self._refresh_tree(); self._draw_blocks()
            else: messagebox.showerror("Error", "Format failed")

    def _on_mount(self):
        if self.controller.is_mounted(): self.controller.unmount()
        else:
            if not self.controller.mount(): messagebox.showerror("Error", "Mount failed")
        self._update_status(); self._refresh_tree(); self._draw_blocks()

    def _on_create_file(self):
        name = self.name_entry.get().strip()
        if not name: messagebox.showwarning("Warning", "Enter a name"); return
        success, error = self.controller.create_file(self.current_path, name)
        if success: self._refresh_tree(); self._draw_blocks(); self.name_entry.delete(0, "end")
        else: messagebox.showerror("Error", f"Creation Failed: {error}")

    def _on_create_folder(self):
        name = self.name_entry.get().strip()
        if not name: messagebox.showwarning("Warning", "Enter a name"); return
        success, error = self.controller.create_folder(self.current_path, name)
        if success: self._refresh_tree(); self._draw_blocks(); self.name_entry.delete(0, "end")
        else: messagebox.showerror("Error", f"Creation Failed: {error}")

    def _on_delete(self):
        if self.selected_file and messagebox.askyesno("Delete", f"Delete {self.selected_file['name']}?"):
            if self.controller.delete_file(self.current_path, self.selected_file['name'].strip())[0]: self.selected_file = None; self._refresh_tree(); self._draw_blocks()
            else: messagebox.showerror("Error", "Delete failed")

    def _on_rename(self):
        if not self.selected_file: return
        new_name = self.name_entry.get().strip()
        if not new_name: new_name = ctk.CTkInputDialog(text="New name:", title="Rename").get_input()
        if new_name and self.controller.rename(self.current_path, self.selected_file['name'].strip(), new_name.strip()): self._refresh_tree(); self.name_entry.delete(0, "end")

    def _on_refresh(self): self._refresh_tree(); self._draw_blocks()

    def _on_canvas_click(self, event):
        x, y = self.block_canvas.canvasx(event.x), self.block_canvas.canvasy(event.y)
        step, offset_x, cols = 36, 5, 11
        col, row = int((x - offset_x) // step), int((y - 10) // step); block_num = row * cols + col
        if 0 <= block_num < 128: self.selected_block = block_num; self._draw_blocks(); self._update_inspector(block_num)

    def _draw_blocks(self):
        self.block_canvas.delete("all")
        if not self.controller.is_mounted(): return
        types, size, gap, cols = self.controller.get_block_types(), 32, 4, 11; step = size + gap
        total_height = ((len(types) + cols - 1) // cols) * step + 20
        self.block_canvas.configure(height=total_height)
        self.block_canvas.configure(scrollregion=(0, 0, cols * step + 10, total_height))
        offset_x = 5
        for i, t in enumerate(types):
            row, col = i // cols, i % cols; x, y = col * step + offset_x, row * step + 10
            self.block_canvas.create_rectangle(x, y, x+size, y+size, fill=self.block_colors.get(t, "#666666"), outline="#dddddd")
            if self.selected_block == i: self.block_canvas.create_rectangle(x-1, y-1, x+size+1, y+size+1, outline="#3498db", width=2)
        self._update_stats()

    def _on_mouse_wheel(self, event): self.block_canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def _update_stats(self):
        if info := self.controller.get_fs_info(): self.stats_text.configure(text=f"Blocks: {info['used_blocks']}/{info['total_blocks']} used | Inodes: {info['used_inodes']}/{info['total_inodes']} used")

    def _update_inspector(self, block_num):
        if info := self.controller.get_block_info(block_num):
            b_type_name = self.controller.get_block_type_name(info['block_type'])
            header = f"Block #{block_num}\nType: {b_type_name}\nStatus: {'Used' if info['is_used'] else 'Free'}\n"
            
            # Find which file owns this block
            owner_text = ""
            if info['is_used'] and info['block_type'] in [4, 5]: # Data or Directory
                if owner := self.controller.find_block_owner(block_num):
                    owner_text = f"Owner: {owner['name']} (Inode #{owner['inode']})\n"
            
            note = "\n[System Metadata]\nThis block contains binary filesystem structure data.\nRaw Preview:\n" if info['block_type'] in [1, 2, 3] else "\nPreview:\n"
            txt = header + owner_text + note + info['preview']
            self.inspector_text.configure(state="normal"); self.inspector_text.delete("1.0", "end"); self.inspector_text.insert("1.0", txt); self.inspector_text.configure(state="disabled")

    def _update_inode_info(self, inode_num):
        if info := self.controller.get_inode_info(inode_num):
            txt = f"Inode #{inode_num}\nName: {info['name']}\nType: {self.controller.get_file_type_name(info['type'])}\nSize: {info['size']} bytes\nParent: {info['parent_inode']}\n\nBlocks:\n" + "".join([f"  [{i}] -> {b}\n" for i, b in enumerate(info['blocks']) if b != 0])
            self.inode_text.configure(state="normal"); self.inode_text.delete("1.0", "end"); self.inode_text.insert("1.0", txt); self.inode_text.configure(state="disabled")

    def _update_status(self):
        mounted = self.controller.is_mounted()
        self.status_label.configure(text=("Mounted" if mounted else "Not Mounted"), text_color=("#2ecc71" if mounted else "#e74c3c"))
        self.mount_btn.configure(text=("Unmount" if mounted else "Mount Disk")); self.path_label.configure(text=f"Path: {self.current_path}")

    def _on_closing(self):
        if self.controller.is_mounted(): self.controller.unmount()
        self.window.destroy()

    def run(self): self._update_status(); self.window.mainloop()