import os
from openai import OpenAI
from flask import jsonify
import json

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

if OPENAI_API_KEY is None:
    raise ValueError("API key is not set. Please set the OPENAI_API_KEY environment variable.")

class ChatAssistant:
    def __init__(self):
        # Ensure API key is set
        self.client = OpenAI(api_key=OPENAI_API_KEY)

    def _create_assistant(self, train_data_path=""):
        """Creates an OpenAI Assistant if not already created."""
        try:
            # Open the file using UTF-8 encoding to avoid charset issues.
            if train_data_path == "" :
                instructions = f"""
                You are a helpful AI assistant that assists users.
                """
            else:
                instructions = f"""
                You are a helpful AI assistant that assists the following transcription. 
                Transcription: \n {train_data}
                """
                with open(train_data_path, 'r', encoding='utf-8') as train_file:
                    train_data = json.load(train_file)
            
            assistant = self.client.beta.assistants.create(
                name="Personal AI Assistant",
                instructions=instructions,
                model="gpt-4o",
            )
                    
            return assistant.id
        except Exception as e:
            print(f"❌ Error creating assistant: {e}")
            return None
        
    def _create_thread(self):
        """Gets an existing thread or creates a new one for conversation history."""
        thread = self.client.beta.threads.create()
        return thread.id

    def summarize_transcription(self, conversation_text, language):
        """Generates a summary from a transcription JSON."""

        prompt = f"""
        Below is a conversation transcript.
        Summarize it in a short paragraph in {language} language.
        Language: {language}

        Conversation:
        {conversation_text}
        """

        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "assistant", "content": prompt}],
            max_tokens=500
        )
        return response.choices[0].message.content

    def extract_key_points(self, conversation_text, language):
        """Extracts key points from a transcription JSON."""

        prompt = f"""
        Below is a conversation transcript.
        Extract only key discussion points in {language} language.
        Language: {language}

        Conversation:
        {conversation_text}
        """

        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "assistant", "content": prompt}],
            max_tokens=500
        )
        
        return response.choices[0].message.content

    def handle_chatbot(self, assistant_id, thread_id, user_message):
        # Step 1: Add user message to the thread
        self.client.beta.threads.messages.create(
            thread_id=thread_id,
            role="user",
            content=user_message
        )

        # Step 2: Run the Assistant
        run = self.client.beta.threads.runs.create(
            thread_id=thread_id,
            assistant_id=assistant_id
        )

        # Step 3: Wait for Completion (Polling)
        while True:
            run_status = self.client.beta.threads.runs.retrieve(
                thread_id=thread_id,
                run_id=run.id
            )
            if run_status.status == "completed":
                break

        # Step 4: Fetch all messages from the conversation thread
        messages = self.client.beta.threads.messages.list(thread_id=thread_id)

        last_message = messages.data[0]
        response = last_message.content[0].text.value

        return response
    
    def ai_assistant(self, request):
        
        """Handles chat interactions with the Assistant and maintains conversation history."""
        
        try:
            
            data = request.get_json()
            assistant_id = data.get('assistant_id', '')
            thread_id = data.get('thread_id', '')
            user_message = data.get('user_message', '')

            response = self.handle_chatbot(assistant_id, thread_id, user_message)
            return jsonify({ "reply": response} )

        except Exception as e:
            return f"❌ Error in chat: {str(e)}"