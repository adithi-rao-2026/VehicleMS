# launcher.py

import webbrowser
import threading
import time
import sys
import os


def open_browser():
    time.sleep(3)
    webbrowser.open("http://127.0.0.1:8001")


def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


# Log file sits next to the exe
log_path = os.path.join(
    os.path.dirname(sys.executable)
    if hasattr(sys, '_MEIPASS')
    else os.path.abspath("."),
    "crash_log.txt"
)


def write_log(msg):
    with open(log_path, "a") as f:
        f.write(msg + "\n")


if __name__ == "__main__":
    try:
        write_log("Starting VehicleMS...")

        import uvicorn
        write_log("uvicorn imported")

        import logging
        logging.disable(logging.CRITICAL)
        write_log("logging disabled")

        threading.Thread(target=open_browser, daemon=True).start()
        write_log("browser thread started")

        config = uvicorn.Config(
            "main:app",
            host="127.0.0.1",
            port=8001,
            reload=False,
            log_config=None,
            access_log=False
        )
        write_log("uvicorn config created")

        server = uvicorn.Server(config)
        write_log("server created, starting...")

        server.run()

    except Exception as e:
        import traceback
        write_log(f"CRASH: {e}")
        write_log(traceback.format_exc())
        input("Press Enter to close...")