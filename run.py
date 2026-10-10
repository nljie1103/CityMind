"""Run local app; open browser once server is accepting connections."""
import socket
import threading
import time
import webbrowser
import uvicorn

HOST='127.0.0.1';PORT=8765

def open_when_ready():
    for _ in range(80):
        try:
            with socket.create_connection((HOST,PORT),timeout=.2):
                webbrowser.open(f'http://{HOST}:{PORT}');return
        except OSError:time.sleep(.25)

if __name__=='__main__':
    threading.Thread(target=open_when_ready,daemon=True).start()
    print(f'\nCityMind 智慧城市智能客服: http://{HOST}:{PORT}\n按 Ctrl+C 停止运行\n')
    uvicorn.run('app:app',host=HOST,port=PORT,log_level='info')
