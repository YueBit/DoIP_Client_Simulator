"""
DoIP (Diagnostics over IP) Client Implementation
ISO 13400-2 compliant client for sending UDS diagnostic messages
"""

import socket
import struct
import time
from typing import Tuple, Optional


class DoIPClient:
    """DoIP client for sending diagnostic messages over IP"""
    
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
    
    # Default Ports
    DEFAULT_PORT = 13400
    
    def __init__(self, target_ip: str, port: int = DEFAULT_PORT, 
                 source_address: int = 0x0E80, target_address: int = 0x1234):
        """
        Initialize DoIP client
        
        Args:
            target_ip: IP address of the DoIP entity
            port: TCP port for DoIP communication (default: 13400)
            source_address: Tester logical address
            target_address: ECU logical address
        """
        self.target_ip = target_ip
        self.port = port
        self.source_address = source_address
        self.target_address = target_address
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.routing_activated = False
        
    def connect(self) -> Tuple[bool, str]:
        """
        Establish TCP connection to DoIP entity
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(5.0)
            self.socket.connect((self.target_ip, self.port))
            self.connected = True
            return True, f"Connected to {self.target_ip}:{self.port}"
        except socket.timeout:
            return False, "Connection timeout"
        except socket.error as e:
            return False, f"Connection error: {e}"
        except Exception as e:
            return False, f"Unexpected error: {e}"
    
    def disconnect(self):
        """Close the DoIP connection"""
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        self.socket = None
        self.connected = False
        self.routing_activated = False
    
    def activate_routing(self, activation_type: int = 0x00) -> Tuple[bool, str, bytes]:
        """
        Send routing activation request
        
        Args:
            activation_type: Type of routing activation (0x00 = default)
            
        Returns:
            Tuple of (success: bool, message: str, response: bytes)
        """
        if not self.connected:
            return False, "Not connected", b''
        
        try:
            # Build routing activation request
            # Payload: Source Address (2) + Activation Type (1) + Reserved (4)
            payload = struct.pack('>HBI', self.source_address, activation_type, 0)
            
            # Build DoIP header
            header = self._build_header(self.ROUTING_ACTIVATION_REQUEST, len(payload))
            
            # Send request
            message = header + payload
            self.socket.send(message)
            
            # Receive response
            response = self._receive_message()
            if not response:
                return False, "No response received", b''
            
            # Parse response
            payload_type, payload_data = self._parse_message(response)
            
            if payload_type == self.ROUTING_ACTIVATION_RESPONSE:
                # Check response code (offset 2 in payload)
                if len(payload_data) >= 3:
                    response_code = payload_data[2]
                    if response_code == 0x10:  # Routing activation successful
                        self.routing_activated = True
                        return True, "Routing activated successfully", response
                    else:
                        return False, f"Routing activation failed with code: 0x{response_code:02X}", response
            
            return False, f"Unexpected response type: 0x{payload_type:04X}", response
            
        except socket.timeout:
            return False, "Routing activation timeout", b''
        except Exception as e:
            return False, f"Routing activation error: {e}", b''
    
    def send_diagnostic(self, data: bytes) -> Tuple[bool, str, bytes]:
        """
        Send diagnostic message
        
        Args:
            data: UDS diagnostic message payload
            
        Returns:
            Tuple of (success: bool, message: str, response: bytes)
        """
        if not self.connected:
            return False, "Not connected", b''
        
        if not self.routing_activated:
            return False, "Routing not activated", b''
        
        try:
            # Build diagnostic message payload
            # Payload: Source Address (2) + Target Address (2) + User Data (N)
            payload = struct.pack('>HH', self.source_address, self.target_address) + data
            
            # Build DoIP header
            header = self._build_header(self.DIAGNOSTIC_MESSAGE, len(payload))
            
            # Send message
            message = header + payload
            self.socket.send(message)
            
            # Receive ACK (optional, some implementations send it)
            time.sleep(0.05)  # Small delay to allow ACK to arrive
            
            # Receive diagnostic response
            response = self._receive_message(timeout=10.0)  # Longer timeout for diagnostic response
            if not response:
                return False, "No response received", b''
            
            # Parse response
            payload_type, payload_data = self._parse_message(response)
            
            if payload_type == self.DIAGNOSTIC_MESSAGE:
                # Extract UDS response (skip source and target address)
                if len(payload_data) >= 4:
                    uds_response = payload_data[4:]
                    return True, "Diagnostic response received", uds_response
                else:
                    return False, "Invalid diagnostic response", response
            elif payload_type == self.DIAGNOSTIC_MESSAGE_NACK:
                nack_code = payload_data[2] if len(payload_data) >= 3 else 0
                return False, f"Diagnostic message NACK: 0x{nack_code:02X}", response
            else:
                return False, f"Unexpected response type: 0x{payload_type:04X}", response
                
        except socket.timeout:
            return False, "Diagnostic message timeout", b''
        except Exception as e:
            return False, f"Diagnostic message error: {e}", b''
    
    def _build_header(self, payload_type: int, payload_length: int) -> bytes:
        """
        Build DoIP header
        
        Args:
            payload_type: DoIP payload type
            payload_length: Length of payload
            
        Returns:
            8-byte DoIP header
        """
        return struct.pack('>BBHI', 
                          self.PROTOCOL_VERSION,
                          self.INVERSE_PROTOCOL_VERSION,
                          payload_type,
                          payload_length)
    
    def _receive_message(self, timeout: float = 5.0) -> bytes:
        """
        Receive a complete DoIP message
        
        Args:
            timeout: Receive timeout in seconds
            
        Returns:
            Complete DoIP message
        """
        if not self.socket:
            return b''
        
        old_timeout = self.socket.gettimeout()
        self.socket.settimeout(timeout)
        
        try:
            # Receive header
            header = b''
            while len(header) < self.HEADER_SIZE:
                chunk = self.socket.recv(self.HEADER_SIZE - len(header))
                if not chunk:
                    return b''
                header += chunk
            
            # Parse header to get payload length
            _, _, _, payload_length = struct.unpack('>BBHI', header)
            
            # Receive payload
            payload = b''
            while len(payload) < payload_length:
                chunk = self.socket.recv(payload_length - len(payload))
                if not chunk:
                    return b''
                payload += chunk
            
            return header + payload
            
        except socket.timeout:
            return b''
        finally:
            self.socket.settimeout(old_timeout)
    
    def _parse_message(self, message: bytes) -> Tuple[int, bytes]:
        """
        Parse DoIP message
        
        Args:
            message: Complete DoIP message
            
        Returns:
            Tuple of (payload_type, payload_data)
        """
        if len(message) < self.HEADER_SIZE:
            return 0, b''
        
        _, _, payload_type, payload_length = struct.unpack('>BBHI', message[:self.HEADER_SIZE])
        payload_data = message[self.HEADER_SIZE:]
        
        return payload_type, payload_data
