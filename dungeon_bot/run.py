import os
import threading
import uvicorn
from bot import main as bot_main
from server import app

PORT = int(os.environ.get("PORT", 8000))


def run_server():
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")


if __name__ == "__main__":
    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    print(f"🌐 Сервер запущен на порту {PORT}")
    bot_main()
