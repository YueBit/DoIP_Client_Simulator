"""
DoIP UDS Diagnostic Tool - Main GUI Application
A desktop application for sending UDS diagnostic messages over DoIP
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
from datetime import datetime
from typing import Optional

from doip_client import DoIPClient
from uds_messages import (
    UDSService, UDSMessageBuilder, 
    parse_uds_response, hex_string_to_bytes, bytes_to_hex_string
)


class DoIPDiagnosticTool:
    """Main application window for DoIP diagnostic tool"""
    
    def __init__(self, root: tk.Tk):
        """Initialize the application"""
        self.root = root
        self.root.title("DoIP UDS Diagnostic Tool")
        self.root.geometry("900x700")
        
        # DoIP client instance
        self.client: Optional[DoIPClient] = None
        self.connected = False
        
        # Create GUI
        self._create_widgets()
        
        # Initialize default values
        self._set_default_values()
        
    def _create_widgets(self):
        """Create all GUI widgets"""
        
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights for resizing
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        # Connection Configuration Frame
        conn_frame = ttk.LabelFrame(main_frame, text="Connection Configuration", padding="10")
        conn_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        conn_frame.columnconfigure(1, weight=1)
        
        # IP Address
        ttk.Label(conn_frame, text="Target IP:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.ip_entry = ttk.Entry(conn_frame, width=20)
        self.ip_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 20), pady=2)
        
        # Port
        ttk.Label(conn_frame, text="Port:").grid(row=0, column=2, sticky=tk.W, pady=2)
        self.port_entry = ttk.Entry(conn_frame, width=10)
        self.port_entry.grid(row=0, column=3, sticky=tk.W, padx=(5, 20), pady=2)
        
        # Source Address
        ttk.Label(conn_frame, text="Source Addr:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.source_addr_entry = ttk.Entry(conn_frame, width=10)
        self.source_addr_entry.grid(row=1, column=1, sticky=tk.W, padx=(5, 20), pady=2)
        
        # Target Address
        ttk.Label(conn_frame, text="Target Addr:").grid(row=1, column=2, sticky=tk.W, pady=2)
        self.target_addr_entry = ttk.Entry(conn_frame, width=10)
        self.target_addr_entry.grid(row=1, column=3, sticky=tk.W, padx=(5, 20), pady=2)
        
        # Connection buttons
        btn_frame = ttk.Frame(conn_frame)
        btn_frame.grid(row=0, column=4, rowspan=2, padx=(10, 0))
        
        self.connect_btn = ttk.Button(btn_frame, text="Connect", command=self._connect, width=12)
        self.connect_btn.grid(row=0, column=0, pady=2)
        
        self.disconnect_btn = ttk.Button(btn_frame, text="Disconnect", command=self._disconnect, 
                                        width=12, state=tk.DISABLED)
        self.disconnect_btn.grid(row=1, column=0, pady=2)
        
        # Status indicator
        self.status_label = ttk.Label(conn_frame, text="● Disconnected", foreground="red")
        self.status_label.grid(row=2, column=0, columnspan=5, sticky=tk.W, pady=(5, 0))
        
        # Message Configuration Frame
        msg_frame = ttk.LabelFrame(main_frame, text="UDS Message Configuration", padding="10")
        msg_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        msg_frame.columnconfigure(1, weight=1)
        
        # Service selection
        ttk.Label(msg_frame, text="Service:").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.service_var = tk.StringVar()
        self.service_combo = ttk.Combobox(msg_frame, textvariable=self.service_var, 
                                          state="readonly", width=40)
        self.service_combo['values'] = self._get_service_list()
        self.service_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=5)
        self.service_combo.bind('<<ComboboxSelected>>', self._on_service_selected)
        
        # Message payload
        ttk.Label(msg_frame, text="Payload (hex):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.payload_entry = ttk.Entry(msg_frame)
        self.payload_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=5)
        
        # Helper text
        helper_label = ttk.Label(msg_frame, text="Enter parameters only (service ID added automatically) or full message for Custom", 
                                font=('TkDefaultFont', 8), foreground='gray')
        helper_label.grid(row=2, column=1, sticky=tk.W, padx=(5, 0))
        
        # Quick Message Buttons Frame
        quick_frame = ttk.LabelFrame(main_frame, text="Quick Messages", padding="10")
        quick_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Row 1
        ttk.Button(quick_frame, text="Default Session (10 01)", 
                  command=lambda: self._quick_message("10 01")).grid(row=0, column=0, padx=2, pady=2)
        ttk.Button(quick_frame, text="Extended Session (10 03)", 
                  command=lambda: self._quick_message("10 03")).grid(row=0, column=1, padx=2, pady=2)
        ttk.Button(quick_frame, text="Tester Present (3E 00)", 
                  command=lambda: self._quick_message("3E 00")).grid(row=0, column=2, padx=2, pady=2)
        
        # Send button (larger, prominent)
        send_frame = ttk.Frame(quick_frame)
        send_frame.grid(row=0, column=3, rowspan=2, padx=(20, 0))
        self.send_btn = ttk.Button(send_frame, text="Send Message", command=self._send_message, 
                                   width=20, state=tk.DISABLED)
        self.send_btn.grid(row=0, column=0, sticky=(tk.N, tk.S), ipadx=15, ipady=15)
        
        # Row 2
        ttk.Button(quick_frame, text="Hard Reset (11 01)", 
                  command=lambda: self._quick_message("11 01")).grid(row=1, column=0, padx=2, pady=2)
        ttk.Button(quick_frame, text="Clear DTC (14 FFFFFF)", 
                  command=lambda: self._quick_message("14 FF FF FF")).grid(row=1, column=1, padx=2, pady=2)
        ttk.Button(quick_frame, text="Clear Log", 
                  command=self._clear_log).grid(row=1, column=2, padx=2, pady=2)
        
        # Log Frame
        log_frame = ttk.LabelFrame(main_frame, text="Message Log", padding="10")
        log_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 0))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # Scrolled text widget for log
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, 
                                                  height=15, state=tk.DISABLED)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure text tags for colored output
        self.log_text.tag_config("timestamp", foreground="gray")
        self.log_text.tag_config("info", foreground="blue")
        self.log_text.tag_config("success", foreground="green")
        self.log_text.tag_config("error", foreground="red")
        self.log_text.tag_config("warning", foreground="orange")
        self.log_text.tag_config("data", foreground="purple")
        
    def _set_default_values(self):
        """Set default values for input fields"""
        self.ip_entry.insert(0, "192.168.1.100")
        self.port_entry.insert(0, "13400")
        self.source_addr_entry.insert(0, "0x0E80")
        self.target_addr_entry.insert(0, "0x1234")
        self.service_combo.current(0)
        
    def _get_service_list(self) -> list:
        """Get list of UDS services for dropdown"""
        return [
            "Custom Message",
            "0x10 - Diagnostic Session Control",
            "0x11 - ECU Reset",
            "0x14 - Clear Diagnostic Information",
            "0x19 - Read DTC Information",
            "0x22 - Read Data By Identifier",
            "0x27 - Security Access",
            "0x2E - Write Data By Identifier",
            "0x2F - Input Output Control By Identifier",
            "0x31 - Routine Control",
            "0x3E - Tester Present",
        ]
    
    def _on_service_selected(self, event=None):
        """Handle service selection"""
        # Clear payload when service changes (except for custom)
        if not self.service_var.get().startswith("Custom"):
            self.payload_entry.delete(0, tk.END)
    
    def _quick_message(self, payload: str):
        """Set quick message payload"""
        self.payload_entry.delete(0, tk.END)
        self.payload_entry.insert(0, payload)
        self.service_var.set("Custom Message")
    
    def _connect(self):
        """Connect to DoIP server"""
        try:
            # Get connection parameters
            ip = self.ip_entry.get().strip()
            port = int(self.port_entry.get().strip())
            source_addr = int(self.source_addr_entry.get().strip(), 16)
            target_addr = int(self.target_addr_entry.get().strip(), 16)
            
            # Validate inputs
            if not ip:
                messagebox.showerror("Error", "Please enter target IP address")
                return
            
            # Create client
            self.client = DoIPClient(ip, port, source_addr, target_addr)
            
            # Connect in background thread
            self._log("info", f"Connecting to {ip}:{port}...")
            threading.Thread(target=self._connect_thread, daemon=True).start()
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"Connection error: {e}")
    
    def _connect_thread(self):
        """Connect to server in background thread"""
        # Connect
        success, message = self.client.connect()
        
        if success:
            self._log("success", message)
            
            # Activate routing
            self._log("info", "Activating routing...")
            success, message, response = self.client.activate_routing()
            
            if success:
                self._log("success", message)
                self._log("data", f"Response: {bytes_to_hex_string(response)}")
                
                # Update UI
                self.connected = True
                self.root.after(0, self._update_connection_ui, True)
            else:
                self._log("error", message)
                if response:
                    self._log("data", f"Response: {bytes_to_hex_string(response)}")
                self.client.disconnect()
                self.root.after(0, self._update_connection_ui, False)
        else:
            self._log("error", message)
            self.root.after(0, self._update_connection_ui, False)
    
    def _disconnect(self):
        """Disconnect from DoIP server"""
        if self.client:
            self.client.disconnect()
            self._log("info", "Disconnected")
        
        self.connected = False
        self._update_connection_ui(False)
    
    def _update_connection_ui(self, connected: bool):
        """Update UI based on connection status"""
        if connected:
            self.status_label.config(text="● Connected", foreground="green")
            self.connect_btn.config(state=tk.DISABLED)
            self.disconnect_btn.config(state=tk.NORMAL)
            self.send_btn.config(state=tk.NORMAL)
            
            # Disable connection fields
            self.ip_entry.config(state=tk.DISABLED)
            self.port_entry.config(state=tk.DISABLED)
            self.source_addr_entry.config(state=tk.DISABLED)
            self.target_addr_entry.config(state=tk.DISABLED)
        else:
            self.status_label.config(text="● Disconnected", foreground="red")
            self.connect_btn.config(state=tk.NORMAL)
            self.disconnect_btn.config(state=tk.DISABLED)
            self.send_btn.config(state=tk.DISABLED)
            
            # Enable connection fields
            self.ip_entry.config(state=tk.NORMAL)
            self.port_entry.config(state=tk.NORMAL)
            self.source_addr_entry.config(state=tk.NORMAL)
            self.target_addr_entry.config(state=tk.NORMAL)
    
    def _send_message(self):
        """Send diagnostic message"""
        if not self.connected or not self.client:
            messagebox.showwarning("Warning", "Not connected to DoIP server")
            return
        
        # Get payload
        payload_str = self.payload_entry.get().strip()
        
        # Get selected service
        service_selection = self.service_var.get()
        
        # If a specific service is selected (not "Custom Message"), prepend the service ID
        if not service_selection.startswith("Custom"):
            # Extract service ID from selection (format: "0xXX - Service Name")
            service_id_str = service_selection.split('-')[0].strip()
            
            # If user entered payload, combine service ID + payload
            if payload_str:
                payload_str = service_id_str + ' ' + payload_str
            else:
                # If no payload entered, just use the service ID
                payload_str = service_id_str
        
        if not payload_str:
            messagebox.showwarning("Warning", "Please enter message payload or select a service")
            return
        
        # Convert to bytes
        success, payload_bytes, error = hex_string_to_bytes(payload_str)
        if not success:
            messagebox.showerror("Error", f"Invalid hex payload: {error}")
            return
        
        # Send in background thread
        self._log("info", f"Sending: {bytes_to_hex_string(payload_bytes)}")
        threading.Thread(target=self._send_message_thread, args=(payload_bytes,), daemon=True).start()
    
    def _send_message_thread(self, payload: bytes):
        """Send message in background thread"""
        success, message, response = self.client.send_diagnostic(payload)
        
        if success:
            # Parse response
            is_positive, description, data = parse_uds_response(response)
            
            if is_positive:
                self._log("success", description)
                self._log("data", f"Response: {bytes_to_hex_string(response)}")
            else:
                self._log("warning", description)
                self._log("data", f"Response: {bytes_to_hex_string(response)}")
        else:
            self._log("error", message)
            if response:
                self._log("data", f"Response: {bytes_to_hex_string(response)}")
    
    def _clear_log(self):
        """Clear the log window"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def _log(self, level: str, message: str):
        """
        Add message to log
        
        Args:
            level: Log level (info, success, error, warning, data)
            message: Message to log
        """
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        def write_log():
            self.log_text.config(state=tk.NORMAL)
            
            # Write timestamp
            self.log_text.insert(tk.END, f"[{timestamp}] ", "timestamp")
            
            # Write message with appropriate color
            self.log_text.insert(tk.END, f"{message}\n", level)
            
            # Auto-scroll to bottom
            self.log_text.see(tk.END)
            
            self.log_text.config(state=tk.DISABLED)
        
        # Schedule UI update on main thread
        self.root.after(0, write_log)


def main():
    """Main entry point"""
    root = tk.Tk()
    app = DoIPDiagnosticTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()
