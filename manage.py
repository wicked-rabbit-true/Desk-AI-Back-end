import os
from dotenv import load_dotenv
from app import create_app, socketio

load_dotenv()
app = create_app()

if __name__ == '__main__':
    
    # Use a specific port and host to avoid socket issues
    host = os.getenv('SERVER_HOST', '127.0.0.1')
    port = int(os.getenv('SERVER_PORT', 8000))
    print(f"Starting Socket.IO server on {host}:{port}")

    socketio.run(app, host=host, port=port, debug=True, use_reloader=False)