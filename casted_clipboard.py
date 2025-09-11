import os
import re
import math
import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog

# ------------- utility helpers ------------- #

WHITESPACE_CHARS = {' ', '\t', '\n', '\r'}

SENTENCE_REGEX = re.compile(r'([.!?])[)"\']?\s')

def approx_tokens(chars: int) -> int:
    # Very rough estimate ~4 chars per token
    return max(1, math.ceil(chars / 4))

def count_code_fences(s: str, end: int) -> int:
    # Count the occurrences of triple backticks up to index `end`
    return s[:end].count("```")

def is_inside_code_fence(s: str, idx: int) -> bool:
    # Inside fence if the number of fences before idx is odd
    return (count_code_fences(s, idx) % 2) == 1

def find_backward_boundary(s: str, start: int, limit: int, mode: str) -> int:
    """
    Find a boundary at or before `limit` but after `start`.
    Returns index to cut at (exclusive). If not found, returns start.
    """
    if mode == "character":
        return limit

    if mode == "word":
        # Prefer last whitespace before limit
        i = limit
        while i > start:
            if s[i - 1] in WHITESPACE_CHARS:
                return i
            i -= 1
        return start

    if mode == "sentence":
        # Find last sentence end before limit
        cut = start
        for m in SENTENCE_REGEX.finditer(s, start, limit):
            cut = m.end()
        return cut if cut > start else start

    if mode == "paragraph":
        # Look for double newline before limit
        idx = s.rfind("\n\n", start, limit)
        if idx != -1:
            return idx + 2
        # Also tolerate Windows newlines
        idx = s.rfind("\r\n\r\n", start, limit)
        if idx != -1:
            return idx + 4
        return start

    # Fallback
    return limit

def find_safe_cut(s: str, start: int, limit: int, mode: str) -> int:
    """
    Try to find a cut boundary that is NOT inside a code fence.
    Prefer boundary <= limit. If that fails, look a bit forward.
    """
    n = len(s)
    limit = min(limit, n)
    # 1) Try backward boundary
    cut = find_backward_boundary(s, start, limit, mode)
    if cut == start:
        # No good boundary behind; allow forward search a little
        forward_window = min(limit + 80, n)
        forward_cut = find_backward_boundary(s, start, forward_window, mode)
        cut = forward_cut if forward_cut > start else limit

    # 2) Avoid cutting inside ``` blocks if reasonably possible
    if is_inside_code_fence(s, cut):
        # Walk backward to find previous safe boundary of same mode
        probe = cut
        steps = 0
        while probe > start and steps < 200:
            probe = find_backward_boundary(s, start, probe - 1, mode)
            if probe <= start:
                break
            if not is_inside_code_fence(s, probe):
                return probe
            steps += 1
        # Walk forward a bit for a safe boundary
        probe = cut
        steps = 0
        while probe < n and steps < 200:
            probe = find_backward_boundary(s, start, min(probe + 50, n), mode)
            if probe <= start:
                # Nothing better
                break
            if not is_inside_code_fence(s, probe):
                return probe
            steps += 1
        # If nothing found, accept original cut (better than hanging)
        return cut

    return cut

def smart_split(text: str, target_size: int, mode: str) -> list:
    """
    Greedy chunking near target_size using boundary mode:
    character | word | sentence | paragraph.
    Attempts to avoid splitting inside code fences.
    """
    parts = []
    i = 0
    n = len(text)
    target_size = max(1, target_size)

    while i < n:
        limit = min(i + target_size, n)
        cut = find_safe_cut(text, i, limit, mode)
        # Guard against zero progress
        if cut <= i:
            cut = min(i + target_size, n)
        parts.append(text[i:cut])
        i = cut
    return parts

def adjust_to_exact_parts(parts: list, num_parts: int) -> list:
    """Merge or further split to land exactly on `num_parts`."""
    if len(parts) == num_parts:
        return parts
    if len(parts) < num_parts:
        # Split the largest chunks until we hit num_parts
        while len(parts) < num_parts:
            # Pick the current largest part
            idx = max(range(len(parts)), key=lambda i: len(parts[i]))
            chunk = parts.pop(idx)
            # Split that chunk in half (character mode to guarantee split)
            mid = len(chunk) // 2
            parts[idx:idx] = [chunk[:mid], chunk[mid:]]
        return parts

    # Too many parts → merge from the end
    while len(parts) > num_parts:
        a = parts.pop()
        parts[-1] += a
    return parts

# ------------- main application ------------- #

class TextSplitterApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("LLM Text Splitter — Casted Clipboard")
        self.root.geometry("1000x760")
        self.root.minsize(880, 640)
        try:
            ttk.Style().theme_use("clam")
        except Exception:
            pass

        # state
        self.split_parts = []
        self.next_copy_index = 0

        # config variables
        self.mode_var = tk.StringVar(value="parts")  # "parts" | "maxchars"
        self.parts_var = tk.StringVar(value="2")
        self.maxchars_var = tk.StringVar(value="3000")
        self.boundary_var = tk.StringVar(value="word")  # character|word|sentence|paragraph
        self.include_prefix_var = tk.BooleanVar(value=True)

        # ---------- layout root grid ---------- #
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        outer = ttk.Frame(self.root, padding="10")
        outer.grid(row=0, column=0, sticky="nsew")
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)

        # ---------- toolbar / controls ---------- #
        controls = ttk.Frame(outer)
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        for c in range(12):
            controls.columnconfigure(c, weight=0)
        controls.columnconfigure(11, weight=1)

        # Mode selector
        ttk.Label(controls, text="Split mode:").grid(row=0, column=0, padx=(0, 6))
        self.mode_cb = ttk.Combobox(
            controls,
            textvariable=self.mode_var,
            values=["parts", "maxchars"],
            width=9,
            state="readonly",
        )
        self.mode_cb.grid(row=0, column=1, padx=(0, 10))
        self.mode_cb.bind("<<ComboboxSelected>>", self._on_mode_change)

        # Parts
        self.parts_row = ttk.Frame(controls)
        self.parts_row.grid(row=0, column=2, padx=(0, 10))
        ttk.Label(self.parts_row, text="Parts:").pack(side=tk.LEFT)
        self.parts_entry = ttk.Spinbox(self.parts_row, from_=1, to=999, textvariable=self.parts_var, width=7)
        self.parts_entry.pack(side=tk.LEFT, padx=(6, 0))

        # Max chars
        self.maxchars_row = ttk.Frame(controls)
        self.maxchars_row.grid(row=0, column=3, padx=(0, 10))
        ttk.Label(self.maxchars_row, text="Max chars/part:").pack(side=tk.LEFT)
        self.maxchars_entry = ttk.Spinbox(self.maxchars_row, from_=1, to=999999, textvariable=self.maxchars_var, width=9)
        self.maxchars_entry.pack(side=tk.LEFT, padx=(6, 0))

        # Boundary
        ttk.Label(controls, text="Boundary:").grid(row=0, column=4, padx=(0, 6))
        self.boundary_cb = ttk.Combobox(
            controls,
            textvariable=self.boundary_var,
            values=["character", "word", "sentence", "paragraph"],
            width=10,
            state="readonly",
        )
        self.boundary_cb.grid(row=0, column=5, padx=(0, 10))

        # Guidance prefix
        self.prefix_chk = ttk.Checkbutton(controls, text="Include guidance prefix", variable=self.include_prefix_var)
        self.prefix_chk.grid(row=0, column=6, padx=(0, 10))

        # Buttons
        self.split_btn = ttk.Button(controls, text="Split  (Ctrl+Enter)", command=self.split_text)
        self.split_btn.grid(row=0, column=7, padx=(0, 6))

        self.copy_next_btn = ttk.Button(controls, text="Copy Next  (F6)", command=self.copy_next)
        self.copy_next_btn.grid(row=0, column=8, padx=(0, 6))

        self.export_btn = ttk.Button(controls, text="Export Parts…", command=self.export_parts)
        self.export_btn.grid(row=0, column=9, padx=(0, 6))

        self.save_btn = ttk.Button(controls, text="Save Original  (Ctrl+S)", command=self.save_text)
        self.save_btn.grid(row=0, column=10, padx=(0, 6))

        self.clear_btn = ttk.Button(controls, text="Clear  (Ctrl+L)", command=self.clear_all)
        self.clear_btn.grid(row=0, column=11, padx=(0, 0), sticky="e")

        # ---------- input area ---------- #
        ttk.Label(outer, text="Paste your text here:").grid(row=1, column=0, sticky="w")
        self.text_input = scrolledtext.ScrolledText(outer, wrap=tk.WORD, height=14, undo=True)
        self.text_input.grid(row=2, column=0, sticky="nsew", pady=(4, 8))
        self.text_input.bind("<KeyRelease>", self.update_stats)
        self.text_input.bind("<ButtonRelease>", self.update_stats)

        # Stats bar (inline, under the text box)
        self.stats_var = tk.StringVar(value="Characters: 0  •  Words: 0  •  Paragraphs: 0  •  ~Tokens: 0")
        self.stats_label = ttk.Label(outer, textvariable=self.stats_var, foreground="#666")
        self.stats_label.grid(row=3, column=0, sticky="w", pady=(0, 6))

        # ---------- results area ---------- #
        self.results_holder = ttk.Labelframe(outer, text="Split Parts", padding="6")
        self.results_holder.grid(row=4, column=0, sticky="nsew")
        outer.rowconfigure(4, weight=1)
        self.results_holder.columnconfigure(0, weight=1)
        self.results_holder.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(self.results_holder)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        toolbar.columnconfigure(0, weight=1)

        self.progress_var = tk.StringVar(value="No parts yet.")
        ttk.Label(toolbar, textvariable=self.progress_var).grid(row=0, column=0, sticky="w")
        self.reset_seq_btn = ttk.Button(toolbar, text="Reset Copy Sequence", command=self.reset_sequence)
        self.reset_seq_btn.grid(row=0, column=1, sticky="e")

        self.parts_notebook = ttk.Notebook(self.results_holder)
        self.parts_notebook.grid(row=1, column=0, sticky="nsew")

        # Hide results until first split
        self.results_holder.grid_remove()

        # ---------- status bar ---------- #
        self.status_var = tk.StringVar(value="Ready.")
        status = ttk.Label(self.root, textvariable=self.status_var, anchor="w", padding=(10, 4))
        status.grid(row=1, column=0, sticky="ew")

        # ---------- key bindings ---------- #
        self.root.bind_all("<Control-Return>", lambda e: self.split_text())
        self.root.bind_all("<F6>", lambda e: self.copy_next())
        self.root.bind_all("<Control-s>", lambda e: self.save_text())
        self.root.bind_all("<Control-S>", lambda e: self.save_text())
        self.root.bind_all("<Control-l>", lambda e: self.clear_all())
        self.root.bind_all("<Control-L>", lambda e: self.clear_all())

        # initialize control visibility + stats
        self._on_mode_change()
        self.update_stats()

    # ----------- UI helpers ----------- #

    def flash_status(self, msg: str, ms: int = 2800):
        self.status_var.set(msg)
        # Auto-clear to Ready after a short moment
        self.root.after(ms, lambda: self.status_var.set("Ready."))

    def _on_mode_change(self, event=None):
        mode = self.mode_var.get()
        if mode == "parts":
            self.parts_row.grid()
            self.maxchars_row.grid_remove()
        else:
            self.maxchars_row.grid()
            self.parts_row.grid_remove()

    def update_stats(self, event=None):
        text = self.text_input.get("1.0", tk.END)
        stripped = text.strip("\n")
        chars = len(stripped)
        words = len(re.findall(r'\S+', stripped))
        paragraphs = len([p for p in stripped.splitlines() if p.strip()])  # non-empty lines
        tokens = approx_tokens(chars)
        self.stats_var.set(f"Characters: {chars:,}  •  Words: {words:,}  •  Paragraphs: {paragraphs:,}  •  ~Tokens: {tokens:,}")

    def _clear_notebook(self):
        for tab in self.parts_notebook.tabs():
            self.parts_notebook.forget(tab)

    def _apply_prefix(self, text: str, i: int, total: int) -> str:
        if total <= 1:
            return text
        if i == 0:
            note = f"[This is part 1 of {total}. Please wait for all parts before responding.]"
        elif i == total - 1:
            note = f"[This is part {i+1} of {total} - the final part. You may now respond.]"
        else:
            note = f"[This is part {i+1} of {total}. Please wait for all parts before responding.]"
        return f"{note}\n\n{text}"

    # ----------- core actions ----------- #

    def split_text(self):
        text = self.text_input.get("1.0", tk.END).strip()
        if not text:
            self.flash_status("Nothing to split. Paste or load some text first.")
            return

        mode = self.mode_var.get()
        boundary = self.boundary_var.get()

        if mode == "parts":
            try:
                num_parts = int(self.parts_var.get())
                if num_parts < 1:
                    raise ValueError
            except ValueError:
                self.flash_status("Invalid number of parts (must be ≥ 1).")
                return
            target_size = max(1, math.ceil(len(text) / num_parts))
            raw_parts = smart_split(text, target_size, boundary)
            parts = adjust_to_exact_parts(raw_parts, num_parts)

        else:  # maxchars
            try:
                maxchars = int(self.maxchars_var.get())
                if maxchars < 1:
                    raise ValueError
            except ValueError:
                self.flash_status("Invalid max characters per part (must be ≥ 1).")
                return
            parts = smart_split(text, maxchars, boundary)

        # Apply optional guidance prefixes
        if self.include_prefix_var.get():
            parts = [self._apply_prefix(p, i, len(parts)) for i, p in enumerate(parts)]

        # update UI
        self.split_parts = parts
        self.next_copy_index = 0
        self._clear_notebook()
        for i, p in enumerate(parts):
            self._create_part_tab(i, p)

        self.results_holder.grid()
        self.progress_var.set(f"Created {len(parts)} part(s). Use 'Copy Next' (F6) to start copying in order.")
        self.flash_status(f"Split complete: {len(parts)} part(s).")

        # Focus first tab for convenience
        if parts:
            self.parts_notebook.select(0)

    def _create_part_tab(self, index: int, text: str):
        frame = ttk.Frame(self.parts_notebook)
        self.parts_notebook.add(frame, text=f"Part {index+1}")

        info = ttk.Frame(frame)
        info.pack(fill="x", padx=8, pady=(6, 2))

        # Length stats
        length = len(text)
        tokens = approx_tokens(length)
        ttk.Label(info, text=f"Part {index+1} — {length:,} chars • ~{tokens:,} tokens").pack(side="left")

        # Copy button (this part)
        ttk.Button(info, text=f"Copy This Part", command=lambda t=text, i=index: self.copy_specific(i, t)).pack(side="right")

        # Text display
        box = scrolledtext.ScrolledText(frame, wrap=tk.WORD, height=20)
        box.pack(fill="both", expand=True, padx=8, pady=(2, 8))
        box.insert("1.0", text)
        box.config(state=tk.DISABLED)

    def copy_specific(self, index: int, text: str):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        # Move notebook focus to this tab; update progress
        self.parts_notebook.select(index)
        self.next_copy_index = min(index + 1, len(self.split_parts))
        self.progress_var.set(f"Copied part {index+1}/{len(self.split_parts)} ✓  — Next: {self.next_copy_index+1 if self.next_copy_index < len(self.split_parts) else '—'}")
        self.flash_status(f"Part {index+1} copied to clipboard.")

    def copy_next(self):
        if not self.split_parts:
            self.flash_status("No parts to copy. Split text first.")
            return
        if self.next_copy_index >= len(self.split_parts):
            self.flash_status("All parts already copied. Reset or copy a specific tab.")
            return
        idx = self.next_copy_index
        text = self.split_parts[idx]
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        self.parts_notebook.select(idx)
        self.next_copy_index += 1
        self.progress_var.set(f"Copied part {idx+1}/{len(self.split_parts)} ✓  — Next: {self.next_copy_index+1 if self.next_copy_index < len(self.split_parts) else '—'}")
        self.flash_status(f"Part {idx+1} copied to clipboard.")

    def reset_sequence(self):
        self.next_copy_index = 0
        self.progress_var.set(f"Sequence reset. Next: 1")
        self.flash_status("Copy sequence reset.")

    def export_parts(self):
        if not self.split_parts:
            self.flash_status("Nothing to export. Split text first.")
            return

        folder = filedialog.askdirectory(mustexist=True, title="Choose export folder")
        if not folder:
            return

        # Ask for a base name pattern in status bar guidance (no popups)
        # We'll use a simple, deterministic scheme: basename_partNN.txt
        base = "split"
        i = 1
        # Avoid overwriting existing files silently
        for idx, part in enumerate(self.split_parts, start=1):
            filename = f"{base}_part{idx:02d}.txt"
            path = os.path.join(folder, filename)
            # Write file
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(part)
            except Exception as e:
                self.flash_status(f"Failed to export at part {idx}: {e}")
                return

        self.flash_status(f"Exported {len(self.split_parts)} files to {folder}")

    def save_text(self):
        text = self.text_input.get("1.0", tk.END).strip()
        if not text:
            self.flash_status("Nothing to save. Paste or load some text first.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Save Original Text"
        )
        if not file_path:
            return

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(text)
            self.flash_status(f"Saved to {file_path}")
        except Exception as e:
            self.flash_status(f"Save failed: {e}")

    def clear_all(self):
        self.text_input.delete("1.0", tk.END)
        self._clear_notebook()
        self.split_parts = []
        self.next_copy_index = 0
        self.results_holder.grid_remove()
        self.progress_var.set("No parts yet.")
        self.update_stats()
        self.flash_status("Cleared.")

# ------------- optional: file loader via menu ------------- #

def main():
    root = tk.Tk()
    app = TextSplitterApp(root)

    # Minimal menu for Load (no popups; status only)
    menubar = tk.Menu(root)
    file_menu = tk.Menu(menubar, tearoff=0)
    def _load_from_file():
        path = filedialog.askopenfilename(
            title="Open Text File",
            filetypes=[("Text files", "*.txt *.md *.markdown *.log"), ("All files", "*.*")]
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            app.text_input.delete("1.0", tk.END)
            app.text_input.insert("1.0", content)
            app.update_stats()
            app.flash_status(f"Loaded {os.path.basename(path)}")
        except Exception as e:
            app.flash_status(f"Load failed: {e}")

    file_menu.add_command(label="Load from File…", command=_load_from_file)
    file_menu.add_separator()
    file_menu.add_command(label="Save Original (Ctrl+S)", command=app.save_text)
    file_menu.add_command(label="Export Parts…", command=app.export_parts)
    file_menu.add_separator()
    file_menu.add_command(label="Clear (Ctrl+L)", command=app.clear_all)
    file_menu.add_separator()
    file_menu.add_command(label="Exit", command=root.destroy)
    menubar.add_cascade(label="File", menu=file_menu)
    root.config(menu=menubar)

    root.mainloop()

if __name__ == "__main__":
    main()