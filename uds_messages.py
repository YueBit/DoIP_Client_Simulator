"""
UDS (Unified Diagnostic Services) Message Builder
ISO 14229-1 compliant UDS service definitions and utilities
"""

from typing import List, Tuple


class UDSService:
    """UDS Service definitions and utilities"""
    
    # UDS Service IDs
    DIAGNOSTIC_SESSION_CONTROL = 0x10
    ECU_RESET = 0x11
    SECURITY_ACCESS = 0x27
    COMMUNICATION_CONTROL = 0x28
    TESTER_PRESENT = 0x3E
    ACCESS_TIMING_PARAMETERS = 0x83
    SECURED_DATA_TRANSMISSION = 0x84
    CONTROL_DTC_SETTING = 0x85
    RESPONSE_ON_EVENT = 0x86
    LINK_CONTROL = 0x87
    READ_DATA_BY_IDENTIFIER = 0x22
    READ_MEMORY_BY_ADDRESS = 0x23
    READ_SCALING_DATA_BY_IDENTIFIER = 0x24
    READ_DATA_BY_PERIODIC_IDENTIFIER = 0x2A
    DYNAMICALLY_DEFINE_DATA_IDENTIFIER = 0x2C
    WRITE_DATA_BY_IDENTIFIER = 0x2E
    WRITE_MEMORY_BY_ADDRESS = 0x3D
    CLEAR_DIAGNOSTIC_INFORMATION = 0x14
    READ_DTC_INFORMATION = 0x19
    INPUT_OUTPUT_CONTROL_BY_IDENTIFIER = 0x2F
    ROUTINE_CONTROL = 0x31
    REQUEST_DOWNLOAD = 0x34
    REQUEST_UPLOAD = 0x35
    TRANSFER_DATA = 0x36
    REQUEST_TRANSFER_EXIT = 0x37
    REQUEST_FILE_TRANSFER = 0x38
    
    # Positive Response Offset
    POSITIVE_RESPONSE = 0x40
    
    # Negative Response Code
    NEGATIVE_RESPONSE = 0x7F
    
    # Diagnostic Session Types
    SESSION_DEFAULT = 0x01
    SESSION_PROGRAMMING = 0x02
    SESSION_EXTENDED = 0x03
    SESSION_SAFETY_SYSTEM = 0x04
    
    # ECU Reset Types
    RESET_HARD = 0x01
    RESET_KEY_OFF_ON = 0x02
    RESET_SOFT = 0x03
    RESET_ENABLE_RAPID_POWER_SHUTDOWN = 0x04
    RESET_DISABLE_RAPID_POWER_SHUTDOWN = 0x05
    
    # Routine Control Types
    ROUTINE_START = 0x01
    ROUTINE_STOP = 0x02
    ROUTINE_REQUEST_RESULTS = 0x03
    
    # Negative Response Codes (NRC)
    NRC_GENERAL_REJECT = 0x10
    NRC_SERVICE_NOT_SUPPORTED = 0x11
    NRC_SUB_FUNCTION_NOT_SUPPORTED = 0x12
    NRC_INCORRECT_MESSAGE_LENGTH = 0x13
    NRC_RESPONSE_TOO_LONG = 0x14
    NRC_BUSY_REPEAT_REQUEST = 0x21
    NRC_CONDITIONS_NOT_CORRECT = 0x22
    NRC_REQUEST_SEQUENCE_ERROR = 0x24
    NRC_REQUEST_OUT_OF_RANGE = 0x31
    NRC_SECURITY_ACCESS_DENIED = 0x33
    NRC_INVALID_KEY = 0x35
    NRC_EXCEED_NUMBER_OF_ATTEMPTS = 0x36
    NRC_REQUIRED_TIME_DELAY_NOT_EXPIRED = 0x37
    NRC_UPLOAD_DOWNLOAD_NOT_ACCEPTED = 0x70
    NRC_TRANSFER_DATA_SUSPENDED = 0x71
    NRC_GENERAL_PROGRAMMING_FAILURE = 0x72
    NRC_WRONG_BLOCK_SEQUENCE_COUNTER = 0x73
    NRC_RESPONSE_PENDING = 0x78
    NRC_SUB_FUNCTION_NOT_SUPPORTED_IN_ACTIVE_SESSION = 0x7E
    NRC_SERVICE_NOT_SUPPORTED_IN_ACTIVE_SESSION = 0x7F
    
    @staticmethod
    def get_service_name(service_id: int) -> str:
        """Get human-readable service name"""
        services = {
            0x10: "DiagnosticSessionControl",
            0x11: "ECUReset",
            0x14: "ClearDiagnosticInformation",
            0x19: "ReadDTCInformation",
            0x22: "ReadDataByIdentifier",
            0x23: "ReadMemoryByAddress",
            0x24: "ReadScalingDataByIdentifier",
            0x27: "SecurityAccess",
            0x28: "CommunicationControl",
            0x2A: "ReadDataByPeriodicIdentifier",
            0x2C: "DynamicallyDefineDataIdentifier",
            0x2E: "WriteDataByIdentifier",
            0x2F: "InputOutputControlByIdentifier",
            0x31: "RoutineControl",
            0x34: "RequestDownload",
            0x35: "RequestUpload",
            0x36: "TransferData",
            0x37: "RequestTransferExit",
            0x38: "RequestFileTransfer",
            0x3D: "WriteMemoryByAddress",
            0x3E: "TesterPresent",
            0x83: "AccessTimingParameters",
            0x84: "SecuredDataTransmission",
            0x85: "ControlDTCSetting",
            0x86: "ResponseOnEvent",
            0x87: "LinkControl",
        }
        return services.get(service_id, f"Unknown (0x{service_id:02X})")
    
    @staticmethod
    def get_nrc_description(nrc: int) -> str:
        """Get description for negative response code"""
        nrcs = {
            0x10: "generalReject",
            0x11: "serviceNotSupported",
            0x12: "subFunctionNotSupported",
            0x13: "incorrectMessageLengthOrInvalidFormat",
            0x14: "responseTooLong",
            0x21: "busyRepeatRequest",
            0x22: "conditionsNotCorrect",
            0x24: "requestSequenceError",
            0x31: "requestOutOfRange",
            0x33: "securityAccessDenied",
            0x35: "invalidKey",
            0x36: "exceedNumberOfAttempts",
            0x37: "requiredTimeDelayNotExpired",
            0x70: "uploadDownloadNotAccepted",
            0x71: "transferDataSuspended",
            0x72: "generalProgrammingFailure",
            0x73: "wrongBlockSequenceCounter",
            0x78: "requestCorrectlyReceived-ResponsePending",
            0x7E: "subFunctionNotSupportedInActiveSession",
            0x7F: "serviceNotSupportedInActiveSession",
        }
        return nrcs.get(nrc, f"Unknown NRC (0x{nrc:02X})")


class UDSMessageBuilder:
    """Helper class to build common UDS messages"""
    
    @staticmethod
    def diagnostic_session_control(session_type: int) -> bytes:
        """Build DiagnosticSessionControl (0x10) message"""
        return bytes([UDSService.DIAGNOSTIC_SESSION_CONTROL, session_type])
    
    @staticmethod
    def ecu_reset(reset_type: int) -> bytes:
        """Build ECUReset (0x11) message"""
        return bytes([UDSService.ECU_RESET, reset_type])
    
    @staticmethod
    def read_data_by_identifier(did: int) -> bytes:
        """Build ReadDataByIdentifier (0x22) message"""
        return bytes([UDSService.READ_DATA_BY_IDENTIFIER, (did >> 8) & 0xFF, did & 0xFF])
    
    @staticmethod
    def write_data_by_identifier(did: int, data: bytes) -> bytes:
        """Build WriteDataByIdentifier (0x2E) message"""
        return bytes([UDSService.WRITE_DATA_BY_IDENTIFIER, (did >> 8) & 0xFF, did & 0xFF]) + data
    
    @staticmethod
    def security_access_request_seed(level: int) -> bytes:
        """Build SecurityAccess (0x27) request seed message"""
        return bytes([UDSService.SECURITY_ACCESS, level])
    
    @staticmethod
    def security_access_send_key(level: int, key: bytes) -> bytes:
        """Build SecurityAccess (0x27) send key message"""
        return bytes([UDSService.SECURITY_ACCESS, level]) + key
    
    @staticmethod
    def tester_present(suppress_positive_response: bool = False) -> bytes:
        """Build TesterPresent (0x3E) message"""
        sub_function = 0x00
        if suppress_positive_response:
            sub_function |= 0x80
        return bytes([UDSService.TESTER_PRESENT, sub_function])
    
    @staticmethod
    def routine_control(routine_type: int, routine_id: int, params: bytes = b'') -> bytes:
        """Build RoutineControl (0x31) message"""
        return bytes([UDSService.ROUTINE_CONTROL, routine_type, 
                     (routine_id >> 8) & 0xFF, routine_id & 0xFF]) + params
    
    @staticmethod
    def clear_diagnostic_information(group: int = 0xFFFFFF) -> bytes:
        """Build ClearDiagnosticInformation (0x14) message"""
        return bytes([UDSService.CLEAR_DIAGNOSTIC_INFORMATION,
                     (group >> 16) & 0xFF, (group >> 8) & 0xFF, group & 0xFF])


def parse_uds_response(response: bytes) -> Tuple[bool, str, bytes]:
    """
    Parse UDS response
    
    Args:
        response: UDS response bytes
        
    Returns:
        Tuple of (is_positive: bool, description: str, data: bytes)
    """
    if not response:
        return False, "Empty response", b''
    
    if response[0] == UDSService.NEGATIVE_RESPONSE:
        # Negative response: 0x7F + SID + NRC
        if len(response) >= 3:
            service_id = response[1]
            nrc = response[2]
            service_name = UDSService.get_service_name(service_id)
            nrc_desc = UDSService.get_nrc_description(nrc)
            return False, f"Negative Response: {service_name} - {nrc_desc}", response
        else:
            return False, "Invalid negative response format", response
    else:
        # Positive response: SID + 0x40 + data
        service_id = response[0] - UDSService.POSITIVE_RESPONSE
        service_name = UDSService.get_service_name(service_id)
        return True, f"Positive Response: {service_name}", response[1:]


def hex_string_to_bytes(hex_string: str) -> Tuple[bool, bytes, str]:
    """
    Convert hex string to bytes
    
    Args:
        hex_string: String containing hex values (e.g., "10 01", "1001", "10,01")
        
    Returns:
        Tuple of (success: bool, data: bytes, error_message: str)
    """
    try:
        # Remove common separators and whitespace
        cleaned = hex_string.replace(' ', '').replace(',', '').replace('-', '').replace('0x', '')
        
        # Check if valid hex
        if not all(c in '0123456789ABCDEFabcdef' for c in cleaned):
            return False, b'', "Invalid hex characters"
        
        # Check if even length
        if len(cleaned) % 2 != 0:
            return False, b'', "Hex string must have even number of characters"
        
        # Convert to bytes
        data = bytes.fromhex(cleaned)
        return True, data, ""
        
    except Exception as e:
        return False, b'', f"Conversion error: {e}"


def bytes_to_hex_string(data: bytes, separator: str = ' ') -> str:
    """
    Convert bytes to hex string
    
    Args:
        data: Bytes to convert
        separator: Separator between bytes (default: space)
        
    Returns:
        Hex string representation
    """
    return separator.join(f'{b:02X}' for b in data)
