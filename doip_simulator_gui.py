"""
DoIP ECU Simulator with GUI
Simulates a DoIP entity with configurable responses for testing
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import socket
import struct
import threading
import time
from datetime import datetime
from typing import Optional, Tuple, Dict

from uds_messages import UDSService, bytes_to_hex_string, hex_string_to_bytes


class DoIPSimulatorGUI:
    """DoIP ECU Simulator with GUI for response configuration"""
    
    # DoIP Protocol Version
    PROTOCOL_VERSION = 0x02
    INVERSE_PROTOCOL_VERSION = 0xFD
    
    # DoIP Payload Types
    ROUTING_ACTIVATION_REQUEST = 0x0005
    ROUTING_ACTIVATION_RESPONSE = 0x0006
    DIAGNOSTIC_MESSAGE = 0x8001
    
    # DoIP Header Size
    HEADER_SIZE = 8
    
    # Routing Activation Response Codes
    RA_SUCCESSFUL = 0x10
    
    def __init__(self, root: tk.Tk):
        """Initialize the simulator GUI"""
        self.root = root
        self.root.title("DoIP ECU Simulator")
        self.root.geometry("1000x750")
        
        # Simulator state
        self.server_socket: Optional[socket.socket] = None
        self.running = False
        self.clients = []
        self.current_session = 0x01  # Default session
        self.security_level = 0x00   # Locked
        
        # Configuration
        self.response_delay = 0.0  # seconds
        self.auto_respond = True
        self.custom_dids: Dict[int, str] = {
            0xF190: "SIMULATOR12345678",  # VIN
            0xF186: "01",  # Active session
            0xF187: "SIM-12345",  # Spare part number
            0xF191: "HW-001",  # Hardware number
        }
        
        # Create GUI
        self._create_widgets()
        self._set_default_values()
        
    def _create_widgets(self):
        """Create all GUI widgets"""
        
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Left panel - Configuration
        left_panel = ttk.Frame(main_frame)
        left_panel.grid(row=0, column=0, rowspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        left_panel.columnconfigure(0, weight=1)
        
        # Server Configuration Frame
        server_frame = ttk.LabelFrame(left_panel, text="Server Configuration", padding="10")
        server_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        server_frame.columnconfigure(1, weight=1)
        
        ttk.Label(server_frame, text="Bind IP:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.ip_entry = ttk.Entry(server_frame)
        self.ip_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=2)
        
        ttk.Label(server_frame, text="Port:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.port_entry = ttk.Entry(server_frame)
        self.port_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=2)
        
        ttk.Label(server_frame, text="ECU Address:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.ecu_addr_entry = ttk.Entry(server_frame)
        self.ecu_addr_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=2)
        
        # Control buttons
        btn_frame = ttk.Frame(server_frame)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=(10, 0))
        
        self.start_btn = ttk.Button(btn_frame, text="Start Simulator", command=self._start_simulator, width=15)
        self.start_btn.grid(row=0, column=0, padx=2)
        
        self.stop_btn = ttk.Button(btn_frame, text="Stop Simulator", command=self._stop_simulator, 
                                   width=15, state=tk.DISABLED)
        self.stop_btn.grid(row=0, column=1, padx=2)
        
        # Status
        self.status_label = ttk.Label(server_frame, text="● Stopped", foreground="red")
        self.status_label.grid(row=4, column=0, columnspan=2, pady=(5, 0))
        
        # Response Configuration Frame
        response_frame = ttk.LabelFrame(left_panel, text="Response Configuration", padding="10")
        response_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        response_frame.columnconfigure(1, weight=1)
        
        ttk.Label(response_frame, text="Response Delay (ms):").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.delay_entry = ttk.Entry(response_frame, width=10)
        self.delay_entry.grid(row=0, column=1, sticky=tk.W, padx=(5, 0), pady=2)
        
        self.auto_respond_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(response_frame, text="Auto Respond to Messages", 
                       variable=self.auto_respond_var).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        # Session State Frame
        state_frame = ttk.LabelFrame(left_panel, text="ECU State", padding="10")
        state_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        state_frame.columnconfigure(1, weight=1)
        
        ttk.Label(state_frame, text="Current Session:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.session_label = ttk.Label(state_frame, text="0x01 (Default)", foreground="blue")
        self.session_label.grid(row=0, column=1, sticky=tk.W, padx=(5, 0), pady=2)
        
        ttk.Label(state_frame, text="Security Level:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.security_label = ttk.Label(state_frame, text="0x00 (Locked)", foreground="red")
        self.security_label.grid(row=1, column=1, sticky=tk.W, padx=(5, 0), pady=2)
        
        # Reset state button
        ttk.Button(state_frame, text="Reset ECU State", command=self._reset_state).grid(
            row=2, column=0, columnspan=2, pady=(10, 0))
        
        # DID Configuration Frame
        did_frame = ttk.LabelFrame(left_panel, text="DID Configuration", padding="10")
        did_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 0))
        did_frame.columnconfigure(1, weight=1)
        did_frame.rowconfigure(5, weight=1)
        
        ttk.Label(did_frame, text="DID (hex):").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.did_entry = ttk.Entry(did_frame, width=10)
        self.did_entry.grid(row=0, column=1, sticky=tk.W, padx=(5, 0), pady=2)
        
        ttk.Label(did_frame, text="Response Data:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.did_data_entry = ttk.Entry(did_frame)
        self.did_data_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(5, 0), pady=2)
        
        ttk.Button(did_frame, text="Add/Update DID", command=self._add_did).grid(
            row=2, column=0, columnspan=2, pady=(5, 0))
        
        ttk.Label(did_frame, text="Configured DIDs:", font=('TkDefaultFont', 8, 'bold')).grid(
            row=3, column=0, columnspan=2, sticky=tk.W, pady=(10, 2))
        
        # DID list
        did_list_frame = ttk.Frame(did_frame)
        did_list_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 5))
        did_list_frame.columnconfigure(0, weight=1)
        did_list_frame.rowconfigure(0, weight=1)
        
        self.did_listbox = tk.Listbox(did_list_frame, height=6)
        self.did_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        did_scroll = ttk.Scrollbar(did_list_frame, orient=tk.VERTICAL, command=self.did_listbox.yview)
        did_scroll.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.did_listbox.config(yscrollcommand=did_scroll.set)
        
        ttk.Button(did_frame, text="Remove Selected DID", command=self._remove_did).grid(
            row=5, column=0, columnspan=2, pady=(0, 0))
        
        # Right panel - Log
        right_panel = ttk.Frame(main_frame)
        right_panel.grid(row=0, column=1, rowspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        right_panel.columnconfigure(0, weight=1)
        right_panel.rowconfigure(1, weight=1)
        
        # Statistics Frame
        stats_frame = ttk.LabelFrame(right_panel, text="Statistics", padding="10")
        stats_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        stats_inner = ttk.Frame(stats_frame)
        stats_inner.grid(row=0, column=0, sticky=(tk.W, tk.E))
        
        ttk.Label(stats_inner, text="Connections:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.connections_label = ttk.Label(stats_inner, text="0", foreground="blue")
        self.connections_label.grid(row=0, column=1, sticky=tk.W)
        
        ttk.Label(stats_inner, text="Messages Received:").grid(row=0, column=2, sticky=tk.W, padx=(20, 10))
        self.rx_count_label = ttk.Label(stats_inner, text="0", foreground="green")
        self.rx_count_label.grid(row=0, column=3, sticky=tk.W)
        
        ttk.Label(stats_inner, text="Messages Sent:").grid(row=0, column=4, sticky=tk.W, padx=(20, 10))
        self.tx_count_label = ttk.Label(stats_inner, text="0", foreground="purple")
        self.tx_count_label.grid(row=0, column=5, sticky=tk.W)
        
        # Log Frame
        log_frame = ttk.LabelFrame(right_panel, text="Message Log", padding="10")
        log_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=20, state=tk.DISABLED)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure text tags
        self.log_text.tag_config("timestamp", foreground="gray")
        self.log_text.tag_config("info", foreground="blue")
        self.log_text.tag_config("success", foreground="green")
        self.log_text.tag_config("error", foreground="red")
        self.log_text.tag_config("warning", foreground="orange")
        self.log_text.tag_config("rx", foreground="green")
        self.log_text.tag_config("tx", foreground="purple")
        
        # Clear log button
        ttk.Button(log_frame, text="Clear Log", command=self._clear_log).grid(row=1, column=0, pady=(5, 0))
        
        # Stats counters
        self.rx_count = 0
        self.tx_count = 0
        
    def _set_default_values(self):
        """Set default values"""
        self.ip_entry.insert(0, "0.0.0.0")
        self.port_entry.insert(0, "13400")
        self.ecu_addr_entry.insert(0, "0x1234")
        self.delay_entry.insert(0, "0")
        self._update_did_list()
        self._update_state_display()
        
    def _start_simulator(self):
        """Start the DoIP simulator"""
        try:
            ip = self.ip_entry.get().strip()
            port = int(self.port_entry.get().strip())
            ecu_address = int(self.ecu_addr_entry.get().strip(), 16)
            
            # Create server socket
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((ip, port))
            self.server_socket.listen(5)
            self.running = True
            
            # Update UI
            self.status_label.config(text="● Running", foreground="green")
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            self.ip_entry.config(state=tk.DISABLED)
            self.port_entry.config(state=tk.DISABLED)
            self.ecu_addr_entry.config(state=tk.DISABLED)
            
            self._log("success", f"DoIP Simulator started on {ip}:{port}")
            self._log("info", f"ECU Logical Address: 0x{ecu_address:04X}")
            
            # Start accept thread
            threading.Thread(target=self._accept_connections, daemon=True).start()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start simulator: {e}")
            self.running = False
            
    def _stop_simulator(self):
        """Stop the DoIP simulator"""
        self.running = False
        
        # Close all clients
        for client in self.clients[:]:
            try:
                client.close()
            except:
                pass
        self.clients.clear()
        
        # Close server
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
            self.server_socket = None
        
        # Update UI
        self.status_label.config(text="● Stopped", foreground="red")
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.ip_entry.config(state=tk.NORMAL)
        self.port_entry.config(state=tk.NORMAL)
        self.ecu_addr_entry.config(state=tk.NORMAL)
        self._update_connections_count()
        
        self._log("info", "DoIP Simulator stopped")
        
    def _accept_connections(self):
        """Accept incoming connections"""
        while self.running:
            try:
                self.server_socket.settimeout(1.0)
                client_socket, client_address = self.server_socket.accept()
                self.clients.append(client_socket)
                self._update_connections_count()
                self._log("info", f"Client connected from {client_address}")
                
                # Handle client in separate thread
                threading.Thread(target=self._handle_client, 
                               args=(client_socket, client_address), daemon=True).start()
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    self._log("error", f"Accept error: {e}")
                    
    def _handle_client(self, client_socket: socket.socket, client_address):
        """Handle client connection"""
        routing_activated = False
        tester_address = 0x0000
        
        try:
            while self.running:
                message = self._receive_message(client_socket)
                if not message:
                    break
                
                payload_type, payload_data = self._parse_message(message)
                
                if payload_type == self.ROUTING_ACTIVATION_REQUEST:
                    response, routing_activated, tester_address = self._handle_routing_activation(payload_data)
                    client_socket.send(response)
                    
                elif payload_type == self.DIAGNOSTIC_MESSAGE:
                    if not routing_activated:
                        self._log("warning", "Diagnostic message received before routing activation")
                        continue
                    
                    if self.auto_respond_var.get():
                        response = self._handle_diagnostic_message(payload_data, tester_address)
                        if response:
                            # Apply delay if configured
                            delay = float(self.delay_entry.get() or 0) / 1000.0
                            if delay > 0:
                                time.sleep(delay)
                            client_socket.send(response)
                            
        except Exception as e:
            self._log("error", f"Client handler error: {e}")
        finally:
            self._log("info", f"Client {client_address} disconnected")
            if client_socket in self.clients:
                self.clients.remove(client_socket)
            self._update_connections_count()
            try:
                client_socket.close()
            except:
                pass
                
    def _handle_routing_activation(self, payload: bytes) -> Tuple[bytes, bool, int]:
        """Handle routing activation request"""
        if len(payload) < 7:
            return b'', False, 0
        
        tester_address = struct.unpack('>H', payload[0:2])[0]
        self._log("info", f"Routing activation from tester 0x{tester_address:04X}")
        
        response_payload = struct.pack('>HBIB', tester_address, self.RA_SUCCESSFUL, 0, 0)
        header = self._build_header(self.ROUTING_ACTIVATION_RESPONSE, len(response_payload))
        
        self._log("success", "Routing activated")
        return header + response_payload, True, tester_address
        
    def _handle_diagnostic_message(self, payload: bytes, tester_address: int) -> bytes:
        """Handle diagnostic message"""
        if len(payload) < 4:
            return b''
        
        source_addr = struct.unpack('>H', payload[0:2])[0]
        target_addr = struct.unpack('>H', payload[2:4])[0]
        uds_data = payload[4:]
        
        self.rx_count += 1
        self._update_rx_count()
        self._log("rx", f"RX: {bytes_to_hex_string(uds_data)}")
        
        # Simulate UDS response
        uds_response = self._simulate_uds_response(uds_data)
        
        self.tx_count += 1
        self._update_tx_count()
        self._log("tx", f"TX: {bytes_to_hex_string(uds_response)}")
        
        response_payload = struct.pack('>HH', target_addr, source_addr) + uds_response
        header = self._build_header(self.DIAGNOSTIC_MESSAGE, len(response_payload))
        
        return header + response_payload
        
    def _simulate_uds_response(self, request: bytes) -> bytes:
        """Simulate UDS response"""
        if not request:
            return self._negative_response(0x00, 0x13)
        
        service_id = request[0]
        
        # Diagnostic Session Control (0x10)
        if service_id == UDSService.DIAGNOSTIC_SESSION_CONTROL:
            if len(request) >= 2:
                session_type = request[1]
                self.current_session = session_type
                self._update_state_display()
                return bytes([0x50, session_type, 0x00, 0x32, 0x01, 0xF4])
            return self._negative_response(service_id, 0x13)
        
        # ECU Reset (0x11)
        elif service_id == UDSService.ECU_RESET:
            if len(request) >= 2:
                return bytes([0x51, request[1]])
            return self._negative_response(service_id, 0x13)
        
        # Read Data By Identifier (0x22)
        elif service_id == UDSService.READ_DATA_BY_IDENTIFIER:
            if len(request) >= 3:
                did = struct.unpack('>H', request[1:3])[0]
                
                # Check custom DIDs
                if did in self.custom_dids:
                    data_str = self.custom_dids[did]
                    if data_str == "01":  # Special case for session
                        data_bytes = bytes([self.current_session])
                    else:
                        # Try hex first, then ASCII
                        success, data_bytes, _ = hex_string_to_bytes(data_str)
                        if not success:
                            data_bytes = data_str.encode('ascii')
                    return bytes([0x62]) + request[1:3] + data_bytes
                else:
                    # Return dummy data
                    return bytes([0x62]) + request[1:3] + bytes([0x01, 0x02, 0x03, 0x04])
            return self._negative_response(service_id, 0x13)
        
        # Security Access (0x27)
        elif service_id == UDSService.SECURITY_ACCESS:
            if len(request) >= 2:
                sub_function = request[1]
                if sub_function % 2 == 1:  # Request seed
                    return bytes([0x67, sub_function, 0x12, 0x34, 0x56, 0x78])
                else:  # Send key
                    self.security_level = sub_function
                    self._update_state_display()
                    return bytes([0x67, sub_function])
            return self._negative_response(service_id, 0x13)
        
        # Write Data By Identifier (0x2E)
        elif service_id == UDSService.WRITE_DATA_BY_IDENTIFIER:
            if len(request) >= 3:
                if self.security_level == 0x00 and self.current_session == 0x01:
                    return self._negative_response(service_id, 0x33)
                return bytes([0x6E]) + request[1:3]
            return self._negative_response(service_id, 0x13)
        
        # Tester Present (0x3E)
        elif service_id == UDSService.TESTER_PRESENT:
            if len(request) >= 2:
                if request[1] & 0x80:
                    return b''
                return bytes([0x7E, request[1] & 0x7F])
            return self._negative_response(service_id, 0x13)
        
        # Routine Control (0x31)
        elif service_id == UDSService.ROUTINE_CONTROL:
            if len(request) >= 4:
                return bytes([0x71, request[1]]) + request[2:4] + bytes([0x00, 0x01])
            return self._negative_response(service_id, 0x13)
        
        # Clear Diagnostic Information (0x14)
        elif service_id == UDSService.CLEAR_DIAGNOSTIC_INFORMATION:
            if len(request) >= 4:
                return bytes([0x54])
            return self._negative_response(service_id, 0x13)
        
        # Read DTC Information (0x19)
        elif service_id == UDSService.READ_DTC_INFORMATION:
            if len(request) >= 2:
                return bytes([0x59, request[1], 0x00, 0x00])
            return self._negative_response(service_id, 0x13)
        
        # Service not supported
        return self._negative_response(service_id, 0x11)
        
    def _negative_response(self, service_id: int, nrc: int) -> bytes:
        """Build negative response"""
        return bytes([0x7F, service_id, nrc])
        
    def _build_header(self, payload_type: int, payload_length: int) -> bytes:
        """Build DoIP header"""
        return struct.pack('>BBHI', self.PROTOCOL_VERSION, self.INVERSE_PROTOCOL_VERSION,
                          payload_type, payload_length)
        
    def _receive_message(self, client_socket: socket.socket) -> bytes:
        """Receive complete DoIP message"""
        try:
            client_socket.settimeout(30.0)
            
            header = b''
            while len(header) < self.HEADER_SIZE:
                chunk = client_socket.recv(self.HEADER_SIZE - len(header))
                if not chunk:
                    return b''
                header += chunk
            
            _, _, _, payload_length = struct.unpack('>BBHI', header)
            
            payload = b''
            while len(payload) < payload_length:
                chunk = client_socket.recv(payload_length - len(payload))
                if not chunk:
                    return b''
                payload += chunk
            
            return header + payload
        except:
            return b''
            
    def _parse_message(self, message: bytes) -> Tuple[int, bytes]:
        """Parse DoIP message"""
        if len(message) < self.HEADER_SIZE:
            return 0, b''
        
        _, _, payload_type, _ = struct.unpack('>BBHI', message[:self.HEADER_SIZE])
        return payload_type, message[self.HEADER_SIZE:]
        
    def _reset_state(self):
        """Reset ECU state"""
        self.current_session = 0x01
        self.security_level = 0x00
        self._update_state_display()
        self._log("info", "ECU state reset to default")
        
    def _update_state_display(self):
        """Update state labels"""
        session_names = {0x01: "Default", 0x02: "Programming", 0x03: "Extended", 0x04: "Safety"}
        session_name = session_names.get(self.current_session, "Unknown")
        self.session_label.config(text=f"0x{self.current_session:02X} ({session_name})")
        
        if self.security_level == 0x00:
            self.security_label.config(text="0x00 (Locked)", foreground="red")
        else:
            self.security_label.config(text=f"0x{self.security_level:02X} (Unlocked)", foreground="green")
            
    def _add_did(self):
        """Add or update DID configuration"""
        try:
            did_str = self.did_entry.get().strip()
            data_str = self.did_data_entry.get().strip()
            
            if not did_str or not data_str:
                messagebox.showwarning("Warning", "Please enter both DID and data")
                return
            
            did = int(did_str, 16)
            self.custom_dids[did] = data_str
            self._update_did_list()
            self._log("info", f"Added/Updated DID 0x{did:04X}")
            
            self.did_entry.delete(0, tk.END)
            self.did_data_entry.delete(0, tk.END)
            
        except ValueError:
            messagebox.showerror("Error", "Invalid DID value")
            
    def _remove_did(self):
        """Remove selected DID"""
        selection = self.did_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a DID to remove")
            return
        
        item = self.did_listbox.get(selection[0])
        did = int(item.split(':')[0].strip(), 16)
        
        if did in self.custom_dids:
            del self.custom_dids[did]
            self._update_did_list()
            self._log("info", f"Removed DID 0x{did:04X}")
            
    def _update_did_list(self):
        """Update DID listbox"""
        self.did_listbox.delete(0, tk.END)
        for did, data in sorted(self.custom_dids.items()):
            self.did_listbox.insert(tk.END, f"0x{did:04X}: {data}")
            
    def _update_connections_count(self):
        """Update connection count label"""
        self.root.after(0, lambda: self.connections_label.config(text=str(len(self.clients))))
        
    def _update_rx_count(self):
        """Update RX count label"""
        self.root.after(0, lambda: self.rx_count_label.config(text=str(self.rx_count)))
        
    def _update_tx_count(self):
        """Update TX count label"""
        self.root.after(0, lambda: self.tx_count_label.config(text=str(self.tx_count)))
        
    def _clear_log(self):
        """Clear log window"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        
    def _log(self, level: str, message: str):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        def write_log():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, f"[{timestamp}] ", "timestamp")
            self.log_text.insert(tk.END, f"{message}\n", level)
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)
        
        self.root.after(0, write_log)


def main():
    """Main entry point"""
    root = tk.Tk()
    app = DoIPSimulatorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
