# DoIP UDS Diagnostic Tool

A Python desktop application for sending UDS (Unified Diagnostic Services) diagnostic messages over DoIP (Diagnostics over IP).

## Features

- Graphical user interface for easy message configuration
- Support for common UDS services (ReadDataByIdentifier, WriteDataByIdentifier, DiagnosticSessionControl, etc.)
- Custom message payload input
- DoIP protocol handling (routing activation, diagnostic messages)
- Real-time message logging and response display
- Configurable target IP address and ports

## Requirements

- Python 3.7 or higher
- No external dependencies (uses Python standard library)

## Installation

1. Ensure Python 3.7+ is installed
2. Clone or download this repository
3. No additional package installation needed

## Usage

### Running the DoIP Client Application

Run the main application:
```bash
python main.py
```

**Configuration:**
1. Enter the target ECU IP address
2. Configure DoIP ports (default: 13400)
3. Set source and target addresses

**Sending Messages:**
1. Select a predefined UDS service or choose "Custom"
2. Enter the message payload in hexadecimal format
3. Click "Send Message"
4. View the response in the log window

### Running the DoIP ECU Simulator (for Testing)

To test the application without real hardware, you can use either simulator:

**GUI Simulator (Recommended):**
```bash
python doip_simulator_gui.py
```

Features:
- Full graphical interface with configurable responses
- Configure custom DID responses
- Adjust response delays
- View ECU state (session, security level)
- Real-time statistics (connections, messages)
- Message logging with color-coded output

**Console Simulator:**
```bash
python doip_simulator.py
```

Runs immediately with defaults or use command-line arguments:
```bash
python doip_simulator.py [ip] [port] [ecu_address]
```

**Testing Setup:**
1. Start the simulator: `python doip_simulator_gui.py` or `python doip_simulator.py`
2. Click "Start Simulator" (GUI) or wait for console message
3. In another terminal/window, run the client: `python main.py`
4. In the client, connect to `127.0.0.1` (localhost)
5. Send diagnostic messages and observe responses in both windows

**Simulator Configuration:**
- Configure custom DID responses (e.g., 0xF190 for VIN)
- Set response delays to simulate real ECU timing
- Monitor ECU session state and security level
- Toggle auto-response on/off

## DoIP Protocol

The tool implements ISO 13400 DoIP protocol:
- Routing activation
- Diagnostic message sending
- Response handling
- Error handling

## UDS Services Supported

- 0x10 - Diagnostic Session Control
- 0x11 - ECU Reset
- 0x22 - Read Data By Identifier
- 0x27 - Security Access
- 0x2E - Write Data By Identifier
- 0x3E - Tester Present
- 0x31 - Routine Control
- Custom message payloads

## License

This is an engineering test utility for development and debugging purposes.
