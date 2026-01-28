"""
DoIP ECU Simulator
Simulates a DoIP entity for testing diagnostic communication
"""

import socket
import struct
import threading
import time
from datetime import datetime
from typing import Optional, Tuple

from uds_messages import UDSService, bytes_to_hex_string


class DoIPSimulator:
    """DoIP ECU Simulator - simulates a DoIP entity for testing"""
    
    # DoIP Protocol Version
    PROTOCOL_VERSION = 0x02
    INVERSE_PROTOCOL_VERSION = 0xFD
    
    # DoIP Payload Types
    ROUTING_ACTIVATION_REQUEST = 0x0005
    ROUTING_ACTIVATION_RESPONSE = 0x0006
    ALIVE_CHECK_REQUEST = 0x0007
    ALIVE_CHECK_RESPONSE = 0x0008
    DIAGNOSTIC_MESSAGE = 0x8001
    DIAGNOSTIC_MESSAGE_ACK = 0x8002
    DIAGNOSTIC_MESSAGE_NACK = 0x8003
    
    # DoIP Header Size
    HEADER_SIZE = 8
    
    # Routing Activation Response Codes
    RA_SUCCESSFUL = 0x10
    RA_DENIED_UNKNOWN_SOURCE = 0x00
    RA_DENIED_NO_RESOURCES = 0x01
    RA_DENIED_DIFFERENT_VERSION = 0x02
    RA_DENIED_AUTHENTICATION_REQUIRED = 0x03
    
    def __init__(self, ip: str = "0.0.0.0", port: int = 13400, 
                 ecu_address: int = 0x1234):
        """
        Initialize DoIP simulator
        
        Args:
            ip: IP address to bind to (0.0.0.0 = all interfaces)
            port: Port to listen on (default: 13400)
            ecu_address: Logical address of simulated ECU
        """
        self.ip = ip
        self.port = port
        self.ecu_address = ecu_address
        self.server_socket: Optional[socket.socket] = None
        self.running = False
        self.clients = []
        
        # Simulation state
        self.current_session = 0x01  # Default session
        self.security_level = 0x00   # Locked
        
    def start(self):
        """Start the DoIP simulator"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.ip, self.port))
            self.server_socket.listen(5)
            self.running = True
            
            self._log("success", f"DoIP Simulator started on {self.ip}:{self.port}")
            self._log("info", f"ECU Logical Address: 0x{self.ecu_address:04X}")
            self._log("info", "Waiting for connections...")
            
            # Accept connections in loop
            while self.running:
                try:
                    self.server_socket.settimeout(1.0)
                    client_socket, client_address = self.server_socket.accept()
                    self._log("info", f"Client connected from {client_address}")
                    
                    # Handle client in separate thread
                    client_thread = threading.Thread(
                        target=self._handle_client,
                        args=(client_socket, client_address),
                        daemon=True
                    )
                    client_thread.start()
                    
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:
                        self._log("error", f"Accept error: {e}")
                    
        except Exception as e:
            self._log("error", f"Failed to start simulator: {e}")
    
    def stop(self):
        """Stop the DoIP simulator"""
        self.running = False
        
        # Close all client connections
        for client in self.clients:
            try:
                client.close()
            except:
                pass
        
        # Close server socket
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        
        self._log("info", "DoIP Simulator stopped")
    
    def _handle_client(self, client_socket: socket.socket, client_address):
        """Handle client connection"""
        self.clients.append(client_socket)
        routing_activated = False
        tester_address = 0x0000
        
        try:
            while self.running:
                # Receive DoIP message
                message = self._receive_message(client_socket)
                if not message:
                    break
                
                # Parse message
                payload_type, payload_data = self._parse_message(message)
                
                if payload_type == self.ROUTING_ACTIVATION_REQUEST:
                    # Handle routing activation
                    response, routing_activated, tester_address = self._handle_routing_activation(payload_data)
                    client_socket.send(response)
                    
                elif payload_type == self.DIAGNOSTIC_MESSAGE:
                    # Handle diagnostic message
                    if not routing_activated:
                        self._log("warning", "Diagnostic message received before routing activation")
                        continue
                    
                    response = self._handle_diagnostic_message(payload_data, tester_address)
                    if response:
                        client_socket.send(response)
                
                elif payload_type == self.ALIVE_CHECK_RESPONSE:
                    # Client responded to alive check
                    self._log("info", "Alive check response received")
                
                else:
                    self._log("warning", f"Unknown payload type: 0x{payload_type:04X}")
                    
        except Exception as e:
            self._log("error", f"Client handler error: {e}")
        finally:
            self._log("info", f"Client {client_address} disconnected")
            try:
                client_socket.close()
            except:
                pass
            if client_socket in self.clients:
                self.clients.remove(client_socket)
    
    def _handle_routing_activation(self, payload: bytes) -> Tuple[bytes, bool, int]:
        """
        Handle routing activation request
        
        Returns:
            Tuple of (response: bytes, activated: bool, tester_address: int)
        """
        if len(payload) < 7:
            self._log("error", "Invalid routing activation request")
            return b'', False, 0
        
        # Parse request
        tester_address = struct.unpack('>H', payload[0:2])[0]
        activation_type = payload[2]
        
        self._log("info", f"Routing activation request from 0x{tester_address:04X}, type: 0x{activation_type:02X}")
        
        # Build response (successful)
        response_code = self.RA_SUCCESSFUL
        response_payload = struct.pack('>HBIB',
                                      tester_address,      # Tester logical address
                                      response_code,       # Response code
                                      0,                   # Reserved
                                      0)                   # Reserved
        
        header = self._build_header(self.ROUTING_ACTIVATION_RESPONSE, len(response_payload))
        response = header + response_payload
        
        self._log("success", f"Routing activated for tester 0x{tester_address:04X}")
        
        return response, True, tester_address
    
    def _handle_diagnostic_message(self, payload: bytes, tester_address: int) -> bytes:
        """
        Handle diagnostic message
        
        Returns:
            DoIP diagnostic message response
        """
        if len(payload) < 4:
            self._log("error", "Invalid diagnostic message")
            return b''
        
        # Parse addresses
        source_addr = struct.unpack('>H', payload[0:2])[0]
        target_addr = struct.unpack('>H', payload[2:4])[0]
        uds_data = payload[4:]
        
        # Log received message
        self._log("data", f"RX: {bytes_to_hex_string(uds_data)}")
        
        # Simulate UDS response
        uds_response = self._simulate_uds_response(uds_data)
        
        # Log response
        self._log("data", f"TX: {bytes_to_hex_string(uds_response)}")
        
        # Build DoIP diagnostic message response
        response_payload = struct.pack('>HH', target_addr, source_addr) + uds_response
        header = self._build_header(self.DIAGNOSTIC_MESSAGE, len(response_payload))
        
        return header + response_payload
    
    def _simulate_uds_response(self, request: bytes) -> bytes:
        """
        Simulate UDS response based on request
        
        Args:
            request: UDS request bytes
            
        Returns:
            UDS response bytes
        """
        if not request:
            return self._negative_response(0x00, 0x13)  # Incorrect message length
        
        service_id = request[0]
        
        # Diagnostic Session Control (0x10)
        if service_id == UDSService.DIAGNOSTIC_SESSION_CONTROL:
            if len(request) >= 2:
                session_type = request[1]
                self.current_session = session_type
                # Positive response: 0x50 + session type + session parameters
                return bytes([0x50, session_type, 0x00, 0x32, 0x01, 0xF4])
            else:
                return self._negative_response(service_id, 0x13)
        
        # ECU Reset (0x11)
        elif service_id == UDSService.ECU_RESET:
            if len(request) >= 2:
                reset_type = request[1]
                # Positive response: 0x51 + reset type
                return bytes([0x51, reset_type])
            else:
                return self._negative_response(service_id, 0x13)
        
        # Read Data By Identifier (0x22)
        elif service_id == UDSService.READ_DATA_BY_IDENTIFIER:
            if len(request) >= 3:
                did = struct.unpack('>H', request[1:3])[0]
                # Simulate some data for common DIDs
                if did == 0xF190:  # VIN
                    return bytes([0x62]) + request[1:3] + b'SIMULATOR12345678'
                elif did == 0xF186:  # Active Diagnostic Session
                    return bytes([0x62]) + request[1:3] + bytes([self.current_session])
                elif did == 0xF187:  # Vehicle Manufacturer Spare Part Number
                    return bytes([0x62]) + request[1:3] + b'SIM-12345'
                elif did == 0xF191:  # Vehicle Manufacturer ECU Hardware Number
                    return bytes([0x62]) + request[1:3] + b'HW-001'
                else:
                    # Return some dummy data
                    return bytes([0x62]) + request[1:3] + bytes([0x01, 0x02, 0x03, 0x04])
            else:
                return self._negative_response(service_id, 0x13)
        
        # Security Access (0x27)
        elif service_id == UDSService.SECURITY_ACCESS:
            if len(request) >= 2:
                sub_function = request[1]
                if sub_function % 2 == 1:  # Request seed
                    # Return seed (simplified - normally would be random)
                    return bytes([0x67, sub_function, 0x12, 0x34, 0x56, 0x78])
                else:  # Send key
                    # Accept any key (simplified - normally would verify)
                    self.security_level = sub_function
                    return bytes([0x67, sub_function])
            else:
                return self._negative_response(service_id, 0x13)
        
        # Write Data By Identifier (0x2E)
        elif service_id == UDSService.WRITE_DATA_BY_IDENTIFIER:
            if len(request) >= 3:
                # Check security access (simplified)
                if self.security_level == 0x00 and self.current_session == 0x01:
                    return self._negative_response(service_id, 0x33)  # Security access denied
                # Positive response
                return bytes([0x6E]) + request[1:3]
            else:
                return self._negative_response(service_id, 0x13)
        
        # Tester Present (0x3E)
        elif service_id == UDSService.TESTER_PRESENT:
            if len(request) >= 2:
                sub_function = request[1]
                if sub_function & 0x80:  # Suppress positive response
                    return b''  # No response
                else:
                    return bytes([0x7E, sub_function & 0x7F])
            else:
                return self._negative_response(service_id, 0x13)
        
        # Routine Control (0x31)
        elif service_id == UDSService.ROUTINE_CONTROL:
            if len(request) >= 4:
                routine_type = request[1]
                routine_id = struct.unpack('>H', request[2:4])[0]
                # Positive response with routine results
                return bytes([0x71, routine_type]) + request[2:4] + bytes([0x00, 0x01])
            else:
                return self._negative_response(service_id, 0x13)
        
        # Clear Diagnostic Information (0x14)
        elif service_id == UDSService.CLEAR_DIAGNOSTIC_INFORMATION:
            if len(request) >= 4:
                # Positive response
                return bytes([0x54])
            else:
                return self._negative_response(service_id, 0x13)
        
        # Read DTC Information (0x19)
        elif service_id == UDSService.READ_DTC_INFORMATION:
            if len(request) >= 2:
                sub_function = request[1]
                # Return positive response with dummy DTC data
                return bytes([0x59, sub_function, 0x00, 0x00])
            else:
                return self._negative_response(service_id, 0x13)
        
        # Service not supported
        else:
            return self._negative_response(service_id, 0x11)
    
    def _negative_response(self, service_id: int, nrc: int) -> bytes:
        """
        Build negative response
        
        Args:
            service_id: Service ID that failed
            nrc: Negative response code
            
        Returns:
            Negative response bytes (0x7F + SID + NRC)
        """
        return bytes([0x7F, service_id, nrc])
    
    def _build_header(self, payload_type: int, payload_length: int) -> bytes:
        """Build DoIP header"""
        return struct.pack('>BBHI',
                          self.PROTOCOL_VERSION,
                          self.INVERSE_PROTOCOL_VERSION,
                          payload_type,
                          payload_length)
    
    def _receive_message(self, client_socket: socket.socket) -> bytes:
        """Receive complete DoIP message"""
        try:
            client_socket.settimeout(30.0)  # 30 second timeout
            
            # Receive header
            header = b''
            while len(header) < self.HEADER_SIZE:
                chunk = client_socket.recv(self.HEADER_SIZE - len(header))
                if not chunk:
                    return b''
                header += chunk
            
            # Parse header
            _, _, _, payload_length = struct.unpack('>BBHI', header)
            
            # Receive payload
            payload = b''
            while len(payload) < payload_length:
                chunk = client_socket.recv(payload_length - len(payload))
                if not chunk:
                    return b''
                payload += chunk
            
            return header + payload
            
        except socket.timeout:
            return b''
        except Exception:
            return b''
    
    def _parse_message(self, message: bytes) -> Tuple[int, bytes]:
        """Parse DoIP message"""
        if len(message) < self.HEADER_SIZE:
            return 0, b''
        
        _, _, payload_type, _ = struct.unpack('>BBHI', message[:self.HEADER_SIZE])
        payload_data = message[self.HEADER_SIZE:]
        
        return payload_type, payload_data
    
    def _log(self, level: str, message: str):
        """Log message to console"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        # ANSI color codes
        colors = {
            "info": "\033[94m",      # Blue
            "success": "\033[92m",   # Green
            "error": "\033[91m",     # Red
            "warning": "\033[93m",   # Yellow
            "data": "\033[95m",      # Magenta
            "reset": "\033[0m"       # Reset
        }
        
        color = colors.get(level, colors["reset"])
        print(f"[{timestamp}] {color}{message}{colors['reset']}")


def main():
    """Main entry point for DoIP simulator"""
    import sys
    
    print("=" * 60)
    print("DoIP ECU Simulator")
    print("=" * 60)
    print()
    
    # Parse command-line arguments or use defaults
    ip = "0.0.0.0"
    port = 13400
    ecu_address = 0x1234
    
    if len(sys.argv) > 1:
        # Command-line arguments provided
        if len(sys.argv) >= 2:
            ip = sys.argv[1]
        if len(sys.argv) >= 3:
            try:
                port = int(sys.argv[2])
            except ValueError:
                print(f"Invalid port '{sys.argv[2]}', using default 13400")
                port = 13400
        if len(sys.argv) >= 4:
            try:
                ecu_address = int(sys.argv[3], 16)
            except ValueError:
                print(f"Invalid ECU address '{sys.argv[3]}', using default 0x1234")
                ecu_address = 0x1234
    else:
        # No arguments - use defaults and start immediately
        print("Starting with default configuration:")
        print(f"  IP: {ip}")
        print(f"  Port: {port}")
        print(f"  ECU Address: 0x{ecu_address:04X}")
        print()
        print("Usage: python doip_simulator.py [ip] [port] [ecu_address]")
        print("Example: python doip_simulator.py 0.0.0.0 13400 0x1234")
        print()
    
    # Create and start simulator
    simulator = DoIPSimulator(ip, port, ecu_address)
    
    # Start in separate thread
    server_thread = threading.Thread(target=simulator.start, daemon=True)
    server_thread.start()
    
    # Wait for user to stop
    try:
        print("Press Ctrl+C to stop the simulator\n")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\nStopping simulator...")
        simulator.stop()
        time.sleep(1)
        print("Simulator stopped")


if __name__ == "__main__":
    main()
