import re
import tkinter as tk
from tkinter import scrolledtext, messagebox
from typing import List, Tuple


# --- PDA CORE LOGIC (Modified from previous version) ---

class HTMLTagValidator:
    """
    Core logic for PDA simulation (Push/Pop stack operations)
    """

    def __init__(self):
        self.stack: List[str] = []
        # Revised Regex:
        # Group 1: Opening tag name (e.g., "html")
        # Group 2: Closing tag name (e.g., "html" from "</html...")
        # Group 3: Self-closing tag name (e.g., "br" from "<br/...")
        # The goal is to isolate just the tag name without attributes or extra characters.
        self.tag_regex = re.compile(r'<\s*(\w+)(?:\s+[^>]*?)?\s*(?<!/)>|</\s*(\w+)\s*>|<\s*(\w+)(?:\s+[^>]*?)/?>',
                                    re.IGNORECASE)

        self.tags_to_process: List[Tuple[str, re.Match]] = []
        self.current_step = 0
        self.is_running = False

    def reset(self, html_string: str) -> None:
        """Initializes the PDA state and extracts all tags from the input string."""
        self.stack = []
        self.current_step = 0
        self.is_running = True

        # Extract all tags and store them with their match object for processing
        # We find all matches, but we only use the non-None group values to determine tag type/name
        self.tags_to_process = [(match.group(0), match) for match in self.tag_regex.finditer(html_string)]

    def step(self) -> Tuple[str, str]:
        """Performs a single transition (step) of the PDA."""

        # Check if processing is complete
        if self.current_step >= len(self.tags_to_process):
            self.is_running = False
            if not self.stack:
                return "END_ACCEPT", "Stack Empty. Tags are balanced. PDA accepts."
            else:
                return "END_REJECT", f"Stack contains unclosed tags: {', '.join(self.stack)}"

        # Get the current tag to process
        full_tag, match = self.tags_to_process[self.current_step]
        self.current_step += 1

        tag_name = None
        action_message = "NO-OP"

        # The groups capture the tag names directly (Group 1: Open, 2: Close, 3: Self-Closing)
        open_name = match.group(1)
        close_name = match.group(2)
        self_close_name = match.group(3)

        # 1. Check for Self-Closing Tag (Group 3)
        if self_close_name:
            tag_name = self_close_name.lower()
            action_message = f"NO-OP: Self-Closing Tag <{tag_name} /> consumed."

        # 2. Check for Closing Tag (Group 2)
        elif close_name:
            closing_tag_name = close_name.lower()

            if not self.stack:
                self.is_running = False
                return "ERROR", f"ERROR: Stack Underflow. Got </{closing_tag_name}> but stack is empty."

            top_of_stack = self.stack.pop()

            # The comparison should now be strictly between two cleaned, lowercased tag names
            if top_of_stack != closing_tag_name:
                self.is_running = False
                return "ERROR", f"ERROR: Tag Mismatch. Expected </{top_of_stack}> but got </{closing_tag_name}> (Improper Nesting)."

            action_message = f"POP/MATCH: Matched <{top_of_stack}> with </{closing_tag_name}>."

        # 3. Check for Opening Tag (Group 1)
        elif open_name:
            opening_tag_name = open_name.lower()
            self.stack.append(opening_tag_name)
            action_message = f"PUSH: Open Tag <{opening_tag_name}> added to stack."

        return "PROCESSING", f"Input: {full_tag} | Action: {action_message}"


# --- TKINTER GUI IMPLEMENTATION  ---

class PDAVisualizerApp:
    def __init__(self, master):
        self.validator = HTMLTagValidator()
        self.master = master
        master.title("HTML/XML Tag PDA Visualizer")
        master.geometry("800x650")
        master.configure(bg="#f4f7f9")

        # Styles
        self.primary_color = "#0078d4"
        self.secondary_color = "#ffc300"
        self.bg_color = "#f4f7f9"
        self.error_color = "#e81123"

        # --- Frames ---
        self.input_frame = tk.Frame(master, bg=self.bg_color, padx=10, pady=10)
        self.input_frame.pack(side=tk.TOP, fill=tk.X)

        self.control_frame = tk.Frame(master, bg=self.bg_color, padx=10, pady=5)
        self.control_frame.pack(side=tk.TOP, fill=tk.X)

        self.main_display_frame = tk.Frame(master, bg=self.bg_color, padx=10, pady=5)
        self.main_display_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.status_frame = tk.Frame(self.main_display_frame, bg="#e0e0e0", bd=1, relief=tk.SOLID, padx=10, pady=5)
        self.status_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(5, 0))

        # --- Input Widgets ---
        tk.Label(self.input_frame, text="HTML/XML Input String:", font=("Inter", 10, "bold"), bg=self.bg_color).pack(
            anchor="w")
        self.input_text = scrolledtext.ScrolledText(self.input_frame, height=5, font=("Inter", 10), wrap=tk.WORD,
                                                    borderwidth=1, relief=tk.SUNKEN)
        self.input_text.pack(fill=tk.X)
        # Using the exact input from the screenshot for testing:
        self.input_text.insert(tk.END, '<html><head></head><body><div><p></p></div></body></html>')

        # --- Control Widgets ---
        self.reset_button = tk.Button(self.control_frame, text="Reset & Load", command=self.reset_simulation,
                                      bg=self.primary_color, fg="white", font=("Inter", 10, "bold"), relief=tk.FLAT)
        self.reset_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.step_button = tk.Button(self.control_frame, text="Step >", command=self.step_simulation,
                                     bg=self.secondary_color, fg="black", font=("Inter", 10, "bold"), relief=tk.FLAT,
                                     state=tk.DISABLED)
        self.step_button.pack(side=tk.LEFT, padx=5, pady=5)

        tk.Label(self.control_frame, text="Input Progress:", font=("Inter", 10), bg=self.bg_color).pack(side=tk.LEFT,
                                                                                                        padx=10)
        self.progress_label = tk.Label(self.control_frame, text="0 / 0", font=("Inter", 10, "bold"), bg=self.bg_color,
                                       fg="#333333")
        self.progress_label.pack(side=tk.LEFT)

        # --- Display Widgets (Canvas for Stack) ---
        tk.Label(self.main_display_frame, text="PDA Stack Visualization (LIFO)", font=("Inter", 12, "bold"),
                 bg=self.bg_color).pack(pady=(10, 5))

        self.canvas = tk.Canvas(self.main_display_frame, bg="white", height=300, borderwidth=2, relief=tk.RIDGE)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=10)

        # --- Status Bar ---
        self.status_label = tk.Label(self.status_frame, text="Ready. Enter HTML and click 'Reset & Load'.",
                                     font=("Inter", 10), bg="#e0e0e0", fg="#333333", anchor="w")
        self.status_label.pack(fill=tk.X)

        # Bind the canvas resize event
        self.canvas.bind("<Configure>", self.draw_stack)

    def draw_stack(self, event=None):
        """Draws the stack on the canvas."""
        self.canvas.delete("all")

        stack_height = len(self.validator.stack)
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        # Stack visualization parameters
        block_height = 40
        stack_margin = 20
        tag_colors = ["#34a853", "#4285f4", "#fbbc04", "#ea4335", "#9b59b6"]  # Visual variety

        # Start drawing from the bottom (Z0)
        current_y = canvas_height - stack_margin - block_height

        if stack_height == 0:
            # Draw empty indicator
            self.canvas.create_text(canvas_width / 2, canvas_height - 50, text="[ STACK EMPTY ]", fill="#cccccc",
                                    font=("Inter", 18, "italic"))

        # Draw stack contents (LIFO: last element in list is the top block)
        for i, tag in enumerate(self.validator.stack):
            color_index = i % len(tag_colors)
            fill_color = tag_colors[color_index]

            # Calculate block dimensions
            x1 = canvas_width / 4
            x2 = canvas_width * 3 / 4
            y1 = current_y
            y2 = current_y + block_height

            # Draw the stack block
            self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill_color, outline="#333333", width=2,
                                         tags="stack_block")

            # Draw the tag name text
            self.canvas.create_text(canvas_width / 2, y1 + block_height / 2, text=tag.upper(), fill="white",
                                    font=("Inter", 12, "bold"))

            current_y -= block_height

        # Draw TOP indicator
        if stack_height > 0:
            self.canvas.create_text(canvas_width * 3 / 4 + 50, current_y + block_height / 2 + block_height,
                                    text="<-- TOP", anchor="w", font=("Inter", 12, "bold"), fill="#000000")

    def reset_simulation(self):
        """Resets the PDA and loads the new input string."""
        html_string = self.input_text.get("1.0", tk.END).strip()
        if not html_string:
            messagebox.showerror("Input Error", "Please provide an HTML/XML string to validate.")
            return

        self.validator.reset(html_string)
        self.draw_stack()
        self.step_button.config(state=tk.NORMAL)
        self.reset_button.config(text="Restart", bg="#e81123")
        self.status_label.config(
            text=f"Loaded {len(self.validator.tags_to_process)} tags. Click 'Step >' to begin simulation.",
            fg="#333333")
        self.progress_label.config(text=f"0 / {len(self.validator.tags_to_process)}")

    def step_simulation(self):
        """Executes one step of the PDA transition function."""
        if not self.validator.is_running:
            return

        status, message = self.validator.step()
        self.draw_stack()

        self.progress_label.config(text=f"{self.validator.current_step} / {len(self.validator.tags_to_process)}")

        if status == "PROCESSING":
            self.status_label.config(text=message, fg=self.primary_color)

        elif status == "END_ACCEPT":
            self.status_label.config(text=message, fg="#34a853")
            self.step_button.config(state=tk.DISABLED)
            self.validator.is_running = False
            messagebox.showinfo("Result", message)

        elif status == "END_REJECT":
            self.status_label.config(text=message, fg=self.error_color)
            self.step_button.config(state=tk.DISABLED)
            self.validator.is_running = False
            messagebox.showerror("Result", message)

        elif status == "ERROR":
            self.status_label.config(text=message, fg=self.error_color)
            self.step_button.config(state=tk.DISABLED)
            self.validator.is_running = False
            messagebox.showerror("Result", message)


if __name__ == "__main__":
    # Tkinter boilerplate setup
    root = tk.Tk()
    app = PDAVisualizerApp(root)
    root.mainloop()
