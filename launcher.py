"""
DoIP Tool Launcher
Launches both the simulator and client applications simultaneously
"""

import subprocess
import sys
import os
import time

def main():
    """Launch both applications"""
    print("=" * 60)
    print("DoIP Tool Launcher")
    print("=" * 60)
    print()
    
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Get Python executable
    python_exe = sys.executable
    
    print("Starting DoIP Simulator GUI...")
    simulator_script = os.path.join(script_dir, "doip_simulator_gui.py")
    simulator_process = subprocess.Popen([python_exe, simulator_script])
    
    # Give simulator a moment to start
    time.sleep(1)
    
    print("Starting DoIP Client Application...")
    client_script = os.path.join(script_dir, "main.py")
    client_process = subprocess.Popen([python_exe, client_script])
    
    print()
    print("Both applications are now running!")
    print("Close both windows or press Ctrl+C here to stop both applications")
    print()
    
    try:
        # Wait for both processes
        simulator_process.wait()
        client_process.wait()
    except KeyboardInterrupt:
        print("\nShutting down applications...")
        simulator_process.terminate()
        client_process.terminate()
        time.sleep(1)
        simulator_process.kill()
        client_process.kill()
        print("Applications stopped")


if __name__ == "__main__":
    main()
