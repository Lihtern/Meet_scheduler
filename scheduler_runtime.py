from __future__ import annotations
import threading, time, schedule
from datetime import datetime

class SchedulerThread(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True); self.running = True
    def run(self):
        while self.running:
            try: schedule.run_pending()
            except Exception as e: print('Schedule error:', e)
            time.sleep(1)
    def stop(self): self.running = False

def schedule_once(dt, fn):
    delta = (dt - datetime.now()).total_seconds()
    threading.Timer(max(0, delta), fn).start()
