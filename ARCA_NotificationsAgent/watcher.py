import time
import subprocess
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import os

WATCH_PATH = r"C:\Users\mahli\ARCA_researcher\outputs"
PYTHONW = r"C:\Users\mahli\anaconda3\pythonw.exe"
SCRIPT = r"C:\Users\mahli\ARCA_researcher\ARCA_NotificationsAgent\notifications_agent.py"

last_trigger = 0  # debounce control


class Handler(FileSystemEventHandler):
    def on_modified(self, event):
        global last_trigger

        if event.is_directory:
            return

        filename = os.path.basename(event.src_path)

        # only react to JSON files
        if filename.endswith(".json"):

            # ---- DEBOUNCE: avoid multiple triggers ----
            now = time.time()
            if now - last_trigger < 3:  # ignore repeated events for 3 seconds
                return
            last_trigger = now

            # ---- RUN SILENT ----
            cmd = [PYTHONW, SCRIPT, "--send"]
            subprocess.Popen(cmd, creationflags=subprocess.CREATE_NO_WINDOW)


if __name__ == "__main__":
    observer = Observer()
    handler = Handler()
    observer.schedule(handler, WATCH_PATH, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()

    observer.join()
