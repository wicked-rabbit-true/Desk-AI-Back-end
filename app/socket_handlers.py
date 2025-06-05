import json
from flask_socketio import SocketIO, emit
from .resources.chat_assistant import ChatAssistant

socketio = SocketIO(cors_allowed_origins="*")
chatBot =  ChatAssistant()

@socketio.on('connect')
def handle_connect():
    print('Client connected')

    thread_id = chatBot._create_thread()
    assistant_id = chatBot._create_assistant()

    emit('create-ai-instance', { 'thread_id': thread_id, 'assistant_id': assistant_id })

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

@socketio.on('user-message')
def handle_message(message):

    print("Received message:", message)  # Log the incoming message
    
    # Safely extract data from the incoming message
    socket_id = message.get('socket_id')
    assistant_id = message.get('assistant_id')
    thread_id = message.get('thread_id')
    user_message = message.get('user_message')   
    
    # Check if required fields are present
    if not all([socket_id, assistant_id, thread_id, user_message]):
        print("Error: Missing required fields in the message.")
        return  # Optionally, emit an error response

    result = chatBot.handle_chatbot(assistant_id, thread_id, user_message)

    # Emit the response back to the specific client using socket_id
    socketio.emit('ai-response', {
        "socketid": socket_id,
        "assistantid": assistant_id,
        "threadid": thread_id,
        "content": result,
        "role": "assistant",
    }, room=socket_id)
