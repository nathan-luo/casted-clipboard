import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import math

class TextSplitterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("LLM Text Splitter")
        self.root.geometry("900x700")
        
        # Store split parts
        self.split_parts = []
        
        # Main container
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Top controls frame
        controls_frame = ttk.Frame(main_frame)
        controls_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Number of parts input
        ttk.Label(controls_frame, text="Number of parts:").grid(row=0, column=0, padx=(0, 5))
        self.parts_var = tk.StringVar(value="2")
        self.parts_entry = ttk.Entry(controls_frame, textvariable=self.parts_var, width=10)
        self.parts_entry.grid(row=0, column=1, padx=(0, 10))
        
        # Buttons
        self.split_btn = ttk.Button(controls_frame, text="Split Text", command=self.split_text)
        self.split_btn.grid(row=0, column=2, padx=5)
        
        self.save_btn = ttk.Button(controls_frame, text="Save as TXT", command=self.save_text)
        self.save_btn.grid(row=0, column=3, padx=5)
        
        self.clear_btn = ttk.Button(controls_frame, text="Clear", command=self.clear_all)
        self.clear_btn.grid(row=0, column=4, padx=5)
        
        # Character count label
        self.char_count_label = ttk.Label(controls_frame, text="Characters: 0")
        self.char_count_label.grid(row=0, column=5, padx=(20, 0))
        
        # Main text area with label
        input_label = ttk.Label(main_frame, text="Paste your text here:")
        input_label.grid(row=1, column=0, sticky=tk.W, pady=(0, 5))
        
        # Text input area
        self.text_input = scrolledtext.ScrolledText(main_frame, wrap=tk.WORD, height=15)
        self.text_input.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.text_input.bind('<KeyRelease>', self.update_char_count)
        self.text_input.bind('<ButtonRelease>', self.update_char_count)
        
        main_frame.rowconfigure(2, weight=1)
        
        # Results frame (initially hidden)
        self.results_frame = ttk.Frame(main_frame)
        self.results_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        self.results_frame.grid_remove()
        
        # Parts display area
        self.parts_notebook = ttk.Notebook(self.results_frame)
        self.parts_notebook.pack(fill=tk.BOTH, expand=True)
        
    def update_char_count(self, event=None):
        """Update character count display"""
        text = self.text_input.get("1.0", tk.END).strip()
        self.char_count_label.config(text=f"Characters: {len(text):,}")
        
    def split_text(self):
        """Split text into specified number of parts"""
        text = self.text_input.get("1.0", tk.END).strip()
        
        if not text:
            messagebox.showwarning("No Text", "Please paste some text first!")
            return
            
        try:
            num_parts = int(self.parts_var.get())
            if num_parts < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid number of parts (1 or more)")
            return
            
        # Clear previous results
        for tab in self.parts_notebook.tabs():
            self.parts_notebook.forget(tab)
        self.split_parts = []
        
        # Calculate split
        text_length = len(text)
        base_part_size = text_length // num_parts
        remainder = text_length % num_parts
        
        # Split the text
        start_idx = 0
        for i in range(num_parts):
            # Distribute remainder across first parts
            part_size = base_part_size + (1 if i < remainder else 0)
            end_idx = start_idx + part_size
            
            # Get the part text
            part_text = text[start_idx:end_idx]
            
            # Add prefixes and suffixes
            if num_parts > 1:
                if i == 0:
                    # First part
                    part_text = f"[This is part 1 of {num_parts} of the message. Please wait for all parts before responding.]\n\n{part_text}"
                elif i == num_parts - 1:
                    # Last part
                    part_text = f"[This is part {i+1} of {num_parts} - the final part of the message. You may now respond.]\n\n{part_text}"
                else:
                    # Middle parts
                    part_text = f"[This is part {i+1} of {num_parts} of the message. Please wait for all parts before responding.]\n\n{part_text}"
            
            self.split_parts.append(part_text)
            
            # Create tab for this part
            self.create_part_tab(i, part_text)
            
            start_idx = end_idx
        
        # Show results
        self.results_frame.grid()
        messagebox.showinfo("Success", f"Text split into {num_parts} parts successfully!")
        
    def create_part_tab(self, index, text):
        """Create a tab for a text part"""
        # Create frame for this tab
        tab_frame = ttk.Frame(self.parts_notebook)
        self.parts_notebook.add(tab_frame, text=f"Part {index + 1}")
        
        # Info label
        info_label = ttk.Label(tab_frame, text=f"Part {index + 1} - {len(text):,} characters")
        info_label.pack(pady=5)
        
        # Copy button
        copy_btn = ttk.Button(tab_frame, text=f"Copy Part {index + 1}", 
                             command=lambda t=text: self.copy_to_clipboard(t, index + 1))
        copy_btn.pack(pady=5)
        
        # Text display
        text_display = scrolledtext.ScrolledText(tab_frame, wrap=tk.WORD, height=20)
        text_display.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        text_display.insert("1.0", text)
        text_display.config(state=tk.DISABLED)
        
    def copy_to_clipboard(self, text, part_num):
        """Copy text to clipboard"""
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        messagebox.showinfo("Copied", f"Part {part_num} copied to clipboard!")
        
    def save_text(self):
        """Save original text as TXT file"""
        text = self.text_input.get("1.0", tk.END).strip()
        
        if not text:
            messagebox.showwarning("No Text", "Please paste some text first!")
            return
            
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(text)
                messagebox.showinfo("Success", f"Text saved to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save file: {str(e)}")
                
    def clear_all(self):
        """Clear all text and results"""
        self.text_input.delete("1.0", tk.END)
        self.results_frame.grid_remove()
        for tab in self.parts_notebook.tabs():
            self.parts_notebook.forget(tab)
        self.split_parts = []
        self.update_char_count()
        

def main():
    root = tk.Tk()
    app = TextSplitterApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()