import subprocess
import os
import sys
import threading
from pathlib import Path
from typing import Optional

class BotManager:
    def __init__(self):
        self.process: Optional[subprocess.Popen] = None
        self.lock = threading.Lock()
        
    def start_bot(self, app_id: str, app_token: str):
        with self.lock:
            # 如果已有进程在运行，先尝试停止
            if self.process and self.process.poll() is None:
                self.process.terminate()
                self.process.wait()
                
            project_root = Path(__file__).resolve().parents[2]
            bot_script = project_root / "qq机器人" / "bot_dev.py"
            
            env = os.environ.copy()
            env["QQBOT_APPID"] = app_id
            env["QQBOT_SECRET"] = app_token
            env["PYTHONIOENCODING"] = "utf-8"
            
            # 使用当前后端的 python 解释器启动 bot
            bot_cwd = project_root / "qq机器人"
            log_file_path = bot_cwd / "botpy.log"
            
            # 这里重定向输出到标准输出或丢弃，因为 botpy 本身配置了存 log
            self.process = subprocess.Popen(
                [sys.executable, str(bot_script)],
                env=env,
                cwd=str(bot_cwd),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT
            )
            
    def stop_bot(self):
        with self.lock:
            if self.process and self.process.poll() is None:
                self.process.terminate()
                self.process.wait()
                self.process = None
                
    def get_bot_status(self) -> bool:
        with self.lock:
            return self.process is not None and self.process.poll() is None

bot_manager = BotManager()
