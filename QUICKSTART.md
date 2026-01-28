# Quick Start Guide

## Option 1: Use the Launcher (Easiest)

Run both applications at once:
```bash
python launcher.py
```

This will automatically start:
1. DoIP Simulator GUI (for simulating an ECU)
2. DoIP Client Application (for sending diagnostic messages)

## Option 2: Manual Launch in Separate Terminals

### In VS Code:

1. **Open Terminal 1** (Ctrl+Shift+`)
   ```bash
   python doip_simulator_gui.py
   ```

2. **Click the "+" button** to open a new terminal (or click the split terminal button)

3. **In Terminal 2**, run:
   ```bash
   python main.py
   ```

### Using Windows Command Prompt or PowerShell:

1. Open **first window**:
   ```bash
   cd C:\Users\hcy1sgh\Desktop\MD\DoIP_Sender
   python doip_simulator_gui.py
   ```

2. Open **second window**:
   ```bash
   cd C:\Users\hcy1sgh\Desktop\MD\DoIP_Sender
   python main.py
   ```

## Option 3: Run Simulator Only (Console Mode)

If you just want to test quickly without the simulator GUI:
```bash
python doip_simulator.py
```

Then in another terminal:
```bash
python main.py
```

## Testing the Connection

1. In the **Simulator GUI**: Click "Start Simulator"
2. In the **Client GUI**: 
   - Set IP to `127.0.0.1`
   - Click "Connect"
   - Try sending messages!

Both applications will now communicate with each other on your local machine.
