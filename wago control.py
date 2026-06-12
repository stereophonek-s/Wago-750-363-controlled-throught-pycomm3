from pycomm3 import CIPDriver
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import json
import os

# Configuration
WAGO_IP = "192.168.11.99"  # Replace with your WAGO device IP

# Assembly instances
OUTPUT_INSTANCE = 102  # Digital Output instance
INPUT_INSTANCE = 108   # Digital Input instance

# Device configuration
NUM_INPUTS = 24  # Total digital inputs
NUM_OUTPUTS = 8  # Total digital outputs
INPUTS_PER_COLUMN = 8
NUM_COLUMNS = 3

# Logic file
LOGIC_FILE = "wago_logic.json"


class WAGOControlGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("WAGO 750-363 Control Panel")
        self.root.geometry("1200x900")
        self.root.resizable(True, True)

        self.ip_address = WAGO_IP
        self.connected = False
        self.input_states = [False] * NUM_INPUTS
        self.output_states = [False] * NUM_OUTPUTS

        # Timer tracking
        self.timers = {}
        # {output_idx: {
        #   'type': 'TON'/'TOF'/'TAC',
        #   'start_time': ms,
        #   'duration': ms,
        #   'accumulated_time': ms (for TAC),
        #   'last_state': bool,
        #   'triggered': bool
        # }}

        # Logic configuration
        self.logic_rules = self.load_logic()
        self.logic_enabled = True

        # Initialize instance attributes
        self.status_label = None
        self.input_labels = []
        self.output_buttons = []
        self.notebook = None
        self.rules_frame = None
        self.rule_entries = []
        self.canvas = None
        self.logic_status_label = None

        self.setup_ui()
        self.auto_refresh()

    @staticmethod
    def load_logic():
        """Load logic rules from file"""
        if os.path.exists(LOGIC_FILE):
            try:
                with open(LOGIC_FILE, 'r') as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def setup_ui(self):
        """Setup the GUI layout with tabs"""
        # Header Frame
        header_frame = ttk.Frame(self.root, padding="10")
        header_frame.pack(fill=tk.X)

        ttk.Label(
            header_frame,
            text="WAGO 750-363 Control Panel",
            font=("Arial", 16, "bold")
        ).pack()

        # Connection Status Frame
        status_frame = ttk.LabelFrame(
            self.root,
            text="Connection Status",
            padding="10"
        )
        status_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(status_frame, text="IP Address:").pack(
            side=tk.LEFT,
            padx=5
        )
        ttk.Label(
            status_frame,
            text=self.ip_address,
            font=("Arial", 10, "bold")
        ).pack(side=tk.LEFT, padx=5)

        self.status_label = ttk.Label(
            status_frame,
            text="● Disconnected",
            foreground="red"
        )
        self.status_label.pack(side=tk.LEFT, padx=20)

        ttk.Button(
            status_frame,
            text="Reconnect",
            command=self.reconnect
        ).pack(side=tk.RIGHT, padx=5)

        # Notebook (tabs)
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Tab 1: Control Panel
        self.create_control_tab()

        # Tab 2: Ladder Logic Editor
        self.create_logic_tab()

    def create_control_tab(self):
        """Create the control panel tab"""
        control_tab = ttk.Frame(self.notebook)
        self.notebook.add(control_tab, text="Control Panel")

        # Main scrollable frame
        main_frame = ttk.Frame(control_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Create canvas with scrollbar
        canvas = tk.Canvas(main_frame, bg="white")
        scrollbar = ttk.Scrollbar(
            main_frame,
            orient="vertical",
            command=canvas.yview
        )
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Digital Inputs Frame (3 columns x 8 rows)
        inputs_frame = ttk.LabelFrame(
            scrollable_frame,
            text=f"Digital Inputs - Read Only ({NUM_INPUTS} total)",
            padding="10"
        )
        inputs_frame.pack(fill=tk.BOTH, padx=5, pady=5)

        # Create 3-column layout
        column_frames = []
        for col in range(NUM_COLUMNS):
            col_frame = ttk.Frame(inputs_frame)
            col_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
            column_frames.append(col_frame)

        self.input_labels = []
        for i in range(NUM_INPUTS):
            col_idx = i % NUM_COLUMNS

            frame = ttk.Frame(column_frames[col_idx])
            frame.pack(fill=tk.X, pady=2)

            ttk.Label(frame, text=f"I{i}:", width=5).pack(
                side=tk.LEFT,
                padx=3
            )

            label = ttk.Label(
                frame,
                text="○ OFF",
                foreground="gray",
                width=10
            )
            label.pack(side=tk.LEFT, padx=5)
            self.input_labels.append(label)

        # Digital Outputs Frame
        outputs_frame = ttk.LabelFrame(
            scrollable_frame,
            text=f"Digital Outputs ({NUM_OUTPUTS} total)",
            padding="10"
        )
        outputs_frame.pack(fill=tk.BOTH, padx=5, pady=5)

        self.output_buttons = []
        for i in range(NUM_OUTPUTS):
            frame = ttk.Frame(outputs_frame)
            frame.pack(fill=tk.X, pady=2)

            ttk.Label(frame, text=f"Output {i}:", width=12).pack(
                side=tk.LEFT,
                padx=5
            )

            btn = ttk.Button(
                frame,
                text="OFF",
                width=8,
                command=lambda idx=i: self.toggle_output(idx)
            )
            btn.pack(side=tk.LEFT, padx=5)
            self.output_buttons.append(btn)

        # Control Buttons Frame
        control_frame = ttk.Frame(scrollable_frame, padding="10")
        control_frame.pack(fill=tk.X)

        ttk.Button(
            control_frame,
            text="Turn All ON",
            command=lambda: self.set_all_outputs(True)
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            control_frame,
            text="Turn All OFF",
            command=lambda: self.set_all_outputs(False)
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            control_frame,
            text="Toggle All",
            command=self.toggle_all_outputs
        ).pack(side=tk.LEFT, padx=5)

        ttk.Label(control_frame, text="Refresh every 500ms").pack(
            side=tk.RIGHT,
            padx=5
        )

    def create_logic_tab(self):
        """Create the ladder logic editor tab"""
        logic_tab = ttk.Frame(self.notebook)
        self.notebook.add(logic_tab, text="Ladder Logic")

        # Instructions
        instr_frame = ttk.LabelFrame(logic_tab, text="Instructions",
                                     padding="10")
        instr_frame.pack(fill=tk.X, padx=10, pady=5)

        instruction_text = (
            "Format: input_condition|timer_type:timer_ms\n"
            "Timer Types:\n"
            "  TON - Output ON after input active for duration\n"
            "  TOF - Output stays ON for duration after input deactivates\n"
            "  TAC - Accumulated time: counts while input is ON. "
            "Output triggers and stays ON if threshold reached\n\n"
            "Examples:\n"
            "  '0' → Output ON when Input 0 is ON\n"
            "  '0|TON:5000' → Output ON 5 sec after Input 0 activates\n"
            "  '0|TOF:3000' → Output stays ON 3 sec after Input 0 "
            "deactivates\n"
            "  '0|TAC:3000' → Input 0 must be ON for 3 sec total. "
            "Once 3 sec reached, Output stays ON permanently"
        )
        ttk.Label(
            instr_frame,
            text=instruction_text,
            wraplength=700,
            justify=tk.LEFT,
            font=("Arial", 8)
        ).pack(fill=tk.X)

        # Status frame
        status_frame = ttk.LabelFrame(logic_tab, text="Logic Status",
                                      padding="10")
        status_frame.pack(fill=tk.X, padx=10, pady=5)

        self.logic_status_label = ttk.Label(
            status_frame,
            text="Logic Enabled: YES",
            foreground="green"
        )
        self.logic_status_label.pack(side=tk.LEFT, padx=5)

        ttk.Button(
            status_frame,
            text="Disable Logic",
            command=self.toggle_logic
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            status_frame,
            text="Reset All Timers",
            command=self.reset_timers
        ).pack(side=tk.LEFT, padx=5)

        # Add/Save buttons frame (at top)
        button_frame = ttk.Frame(logic_tab, padding="10")
        button_frame.pack(fill=tk.X)

        ttk.Button(
            button_frame,
            text="Add Rule",
            command=self.add_rule
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame,
            text="Save Rules",
            command=self.save_rules
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame,
            text="Clear All Rules",
            command=self.clear_all_rules
        ).pack(side=tk.LEFT, padx=5)

        # Logic rules frame
        rules_frame = ttk.LabelFrame(logic_tab, text="Logic Rules",
                                     padding="10")
        rules_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Scrollable rules list
        self.canvas = tk.Canvas(rules_frame, bg="white", height=300)
        scrollbar = ttk.Scrollbar(
            rules_frame,
            orient="vertical",
            command=self.canvas.yview
        )
        self.rules_frame = ttk.Frame(self.canvas)

        self.rules_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )

        self.canvas.create_window(
            (0, 0),
            window=self.rules_frame,
            anchor="nw"
        )
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.rule_entries = []
        self.populate_rules()

    def toggle_logic(self):
        """Toggle logic on/off"""
        self.logic_enabled = not self.logic_enabled
        if self.logic_enabled:
            self.logic_status_label.config(
                text="Logic Enabled: YES",
                foreground="green"
            )
        else:
            self.logic_status_label.config(
                text="Logic Enabled: NO",
                foreground="red"
            )

    def reset_timers(self):
        """Reset all timers"""
        self.timers.clear()
        messagebox.showinfo("Success", "All timers reset!")

    def populate_rules(self):
        """Populate rules in the logic editor"""
        # Clear existing widgets
        for widget in self.rules_frame.winfo_children():
            widget.destroy()

        self.rule_entries = []

        # If no rules exist, populate empty slots for each output
        if not self.logic_rules:
            for i in range(NUM_OUTPUTS):
                self.add_rule_widget(i, "")
        else:
            # Populate existing rules
            for output_idx in range(NUM_OUTPUTS):
                conditions = self.logic_rules.get(str(output_idx), "")
                self.add_rule_widget(output_idx, conditions)

    def add_rule_widget(self, output_idx, conditions):
        """Add a rule widget to the editor"""
        rule_frame = ttk.Frame(self.rules_frame, relief=tk.RIDGE,
                               borderwidth=1)
        rule_frame.pack(fill=tk.X, pady=5, padx=5)

        # Output label
        ttk.Label(
            rule_frame,
            text=f"Output {output_idx}:",
            font=("Arial", 10, "bold"),
            width=12
        ).pack(side=tk.LEFT, padx=5, pady=5)

        # Conditions entry
        cond_var = tk.StringVar(value=conditions)
        entry = ttk.Entry(rule_frame, textvariable=cond_var, width=50)
        entry.pack(side=tk.LEFT, padx=5, pady=5, fill=tk.X, expand=True)

        # Delete button
        ttk.Button(
            rule_frame,
            text="Delete",
            command=lambda oi=output_idx: self.delete_rule(oi)
        ).pack(side=tk.LEFT, padx=5, pady=5)

        self.rule_entries.append((output_idx, cond_var))

    def add_rule(self):
        """Add a new empty rule"""
        next_output = max(
            (int(k) for k in self.logic_rules.keys()),
            default=-1
        ) + 1

        if next_output < NUM_OUTPUTS:
            self.logic_rules[str(next_output)] = ""
            self.add_rule_widget(next_output, "")
            # Refresh canvas scroll region
            self.rules_frame.update_idletasks()
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        else:
            messagebox.showwarning(
                "Warning",
                f"Maximum {NUM_OUTPUTS} rules allowed!"
            )

    def delete_rule(self, output_idx):
        """Delete a rule"""
        if str(output_idx) in self.logic_rules:
            del self.logic_rules[str(output_idx)]
        self.populate_rules()

    def clear_all_rules(self):
        """Clear all rules"""
        if messagebox.askyesno("Confirm", "Clear all rules?"):
            self.logic_rules.clear()
            self.populate_rules()

    def save_rules(self):
        """Save rules to file"""
        # Update rules from entries
        self.logic_rules.clear()
        for output_idx, cond_var in self.rule_entries:
            conditions = cond_var.get().strip()
            if conditions:
                self.logic_rules[str(output_idx)] = conditions

        # Save to file
        try:
            with open(LOGIC_FILE, 'w') as f:
                json.dump(self.logic_rules, f, indent=2)
            messagebox.showinfo("Success", "Rules saved!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save rules: {e}")

    def evaluate_logic(self):
        """Evaluate ladder logic with TON/TOF/TAC timers"""
        if not self.logic_enabled:
            return

        new_outputs = [False] * NUM_OUTPUTS
        current_time = time.time() * 1000  # milliseconds

        for output_idx_str, conditions in self.logic_rules.items():
            output_idx = int(output_idx_str)

            if not conditions.strip():
                continue

            try:
                # Parse conditions with optional timer
                timer_type = None
                timer_ms = 0

                if '|' in conditions:
                    condition_part, timer_part = conditions.split('|')
                    if ':' in timer_part:
                        timer_type, timer_duration = timer_part.split(':')
                        timer_type = timer_type.strip().upper()
                        timer_ms = int(timer_duration.strip())
                    conditions = condition_part

                # Parse input indices
                input_indices = [
                    int(i.strip())
                    for i in conditions.split(',')
                ]

                # Check if all conditions are met (AND logic)
                condition_met = True
                for idx in input_indices:
                    if idx >= len(self.input_states):
                        condition_met = False
                        break
                    if not self.input_states[idx]:
                        condition_met = False
                        break

                # Handle different timer types
                if timer_type == "TON":
                    # Timer ON Delay
                    if condition_met:
                        if output_idx not in self.timers:
                            self.timers[output_idx] = {
                                'type': 'TON',
                                'start_time': current_time,
                                'duration': timer_ms,
                                'last_state': True
                            }

                        elapsed = (
                            current_time -
                            self.timers[output_idx]['start_time']
                        )
                        if elapsed >= timer_ms:
                            new_outputs[output_idx] = True
                            del self.timers[output_idx]
                    else:
                        if output_idx in self.timers:
                            del self.timers[output_idx]

                elif timer_type == "TOF":
                    # Timer OFF Delay
                    if condition_met:
                        new_outputs[output_idx] = True
                        if output_idx in self.timers:
                            del self.timers[output_idx]
                    else:
                        if output_idx not in self.timers:
                            self.timers[output_idx] = {
                                'type': 'TOF',
                                'start_time': current_time,
                                'duration': timer_ms
                            }

                        elapsed = (
                            current_time -
                            self.timers[output_idx]['start_time']
                        )
                        if elapsed < timer_ms:
                            new_outputs[output_idx] = True
                        else:
                            del self.timers[output_idx]

                elif timer_type == "TAC":
                    # Timer Accumulated - stays ON after threshold reached
                    if output_idx in self.timers:
                        # Already triggered, stay ON
                        new_outputs[output_idx] = True
                    else:
                        # First time, create timer
                        if condition_met:
                            if output_idx not in self.timers:
                                self.timers[output_idx] = {
                                    'type': 'TAC',
                                    'start_time': current_time,
                                    'accumulated_time': 0,
                                    'duration': timer_ms,
                                    'last_state': True,
                                    'triggered': False
                                }

                            # Count accumulated time while condition is met
                            if self.timers[output_idx]['last_state']:
                                elapsed = (
                                    current_time -
                                    self.timers[output_idx]['start_time']
                                )
                                self.timers[output_idx][
                                    'accumulated_time'
                                ] = elapsed

                                # Check if threshold reached
                                if (
                                    self.timers[output_idx][
                                        'accumulated_time'
                                    ] >= timer_ms
                                ):
                                    self.timers[output_idx][
                                        'triggered'
                                    ] = True

                            if self.timers[output_idx]['triggered']:
                                new_outputs[output_idx] = True

                            self.timers[output_idx]['last_state'] = (
                                condition_met
                            )
                        else:
                            # Condition no longer met, pause accumulation
                            if (
                                output_idx in self.timers and
                                self.timers[output_idx][
                                    'triggered'
                                ]
                            ):
                                # Output stays ON if already triggered
                                new_outputs[output_idx] = True

                            if output_idx in self.timers:
                                self.timers[output_idx][
                                    'last_state'
                                ] = condition_met

                else:
                    # No timer, direct control
                    if condition_met:
                        new_outputs[output_idx] = True

            except (ValueError, IndexError):
                continue

        # Apply logic outputs
        for idx, state in enumerate(new_outputs):
            if idx < NUM_OUTPUTS:
                self.output_states[idx] = state

        # Send to device
        output_byte = sum(
            1 << i for i, state in enumerate(self.output_states)
            if state
        )
        self.set_output(output_byte)

    def test_connection(self):
        """Test connection to WAGO device"""
        try:
            device_info = CIPDriver(self.ip_address).list_identity(
                self.ip_address
            )
            if device_info:
                return True
        except Exception:
            pass
        return False

    def reconnect(self):
        """Manually reconnect to device"""
        self.connected = self.test_connection()
        if self.connected:
            self.status_label.config(
                text="● Connected",
                foreground="green"
            )
            messagebox.showinfo("Success", "Connected to WAGO device!")
            self.refresh_display()
        else:
            self.status_label.config(
                text="● Disconnected",
                foreground="red"
            )
            messagebox.showerror(
                "Error",
                "Failed to connect to WAGO device!"
            )

    def read_inputs(self):
        """Read digital inputs from device"""
        try:
            with CIPDriver(self.ip_address) as wago:
                response = wago.generic_message(
                    service=b'\x0E',
                    class_code=4,
                    instance=INPUT_INSTANCE,
                    attribute=3,
                )

                if response.value:
                    input_bytes = response.value
                    self.input_states = []
                    for byte_idx in range(
                        min(len(input_bytes), (NUM_INPUTS + 7) // 8)
                    ):
                        for bit_idx in range(8):
                            if len(self.input_states) < NUM_INPUTS:
                                state = bool(
                                    (input_bytes[byte_idx] >> bit_idx) & 1
                                )
                                self.input_states.append(state)
                    return True
        except Exception:
            pass
        return False

    def read_outputs(self):
        """Read digital outputs from device"""
        try:
            with CIPDriver(self.ip_address) as wago:
                response = wago.generic_message(
                    service=b'\x0E',
                    class_code=4,
                    instance=OUTPUT_INSTANCE,
                    attribute=3,
                )

                if response.value:
                    output_byte = response.value[0]
                    self.output_states = [
                        bool((output_byte >> i) & 1)
                        for i in range(NUM_OUTPUTS)
                    ]
                    return True
        except Exception:
            pass
        return False

    def set_output(self, output_value):
        """Set output value on device"""
        try:
            with CIPDriver(self.ip_address) as wago:
                wago.generic_message(
                    service=b'\x10',
                    class_code=4,
                    instance=OUTPUT_INSTANCE,
                    attribute=3,
                    request_data=bytes([output_value & 0xFF]),
                )
            return True
        except Exception:
            return False

    def toggle_output(self, index):
        """Toggle a single output manually"""
        self.output_states[index] = not self.output_states[index]
        output_byte = sum(
            1 << i for i, state in enumerate(self.output_states)
            if state
        )

        if self.set_output(output_byte):
            self.refresh_display()
        else:
            messagebox.showerror("Error", "Failed to set output!")
            self.output_states[index] = not self.output_states[index]

    def set_all_outputs(self, state):
        """Set all outputs to ON or OFF"""
        if not self.connected:
            messagebox.showwarning(
                "Warning",
                "Not connected to device!"
            )
            return

        self.output_states = [state] * NUM_OUTPUTS
        output_byte = 0xFF if state else 0x00

        if self.set_output(output_byte):
            self.refresh_display()
        else:
            messagebox.showerror("Error", "Failed to set outputs!")

    def toggle_all_outputs(self):
        """Toggle all outputs"""
        if not self.connected:
            messagebox.showwarning(
                "Warning",
                "Not connected to device!"
            )
            return

        self.output_states = [not state for state in self.output_states]
        output_byte = sum(
            1 << i for i, state in enumerate(self.output_states)
            if state
        )

        if self.set_output(output_byte):
            self.refresh_display()
        else:
            messagebox.showerror("Error", "Failed to set outputs!")

    def refresh_display(self):
        """Update the GUI with current states"""
        # Update input labels
        for i, state in enumerate(self.input_states):
            if i < len(self.input_labels):
                text = "● ON" if state else "○ OFF"
                color = "green" if state else "gray"
                self.input_labels[i].config(text=text, foreground=color)

        # Update output buttons
        for i, state in enumerate(self.output_states):
            if i < len(self.output_buttons):
                text = "ON" if state else "OFF"
                self.output_buttons[i].config(text=text)

    def auto_refresh(self):
        """Auto-refresh inputs and outputs every 500ms"""
        def refresh_thread():
            while True:
                # Test connection if not connected
                if not self.connected:
                    self.connected = self.test_connection()
                    if self.connected:
                        self.status_label.config(
                            text="● Connected",
                            foreground="green"
                        )
                    else:
                        self.status_label.config(
                            text="● Disconnected",
                            foreground="red"
                        )

                # Read data if connected
                if self.connected:
                    self.read_inputs()
                    self.read_outputs()

                    # Evaluate ladder logic
                    self.evaluate_logic()

                    self.refresh_display()

                time.sleep(0.5)

        thread = threading.Thread(target=refresh_thread, daemon=True)
        thread.start()


def main():
    root = tk.Tk()
    WAGOControlGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()