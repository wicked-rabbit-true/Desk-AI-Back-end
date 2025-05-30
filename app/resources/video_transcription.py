import os
import json
import ffmpeg  # from ffmpeg-python
from ffmpeg._run import Error as FFmpegError
from flask import jsonify
from openai import OpenAI
from utils.upload import upload_file

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mp3', 'wav', 'wmv', 'm4a', 'ogg', 'webm', 'pdf', 'doc', 'docx'}

if not OPENAI_API_KEY:
    raise ValueError("API key is not set. Please set the OPENAI_API_KEY environment variable.")

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

class VideoTranscription:
    def __init__(self):
        self.client = OpenAI(api_key=OPENAI_API_KEY)

    def upload(self, request):
        """Uploads a video/audio file."""
        file = request.files.get('file')
        if not file:
            return jsonify({"error": "No file provided"}), 400

        if not allowed_file(file.filename):
            return jsonify({"error": "Unsupported file type"}), 400

        uploads_dir = os.path.join(os.getcwd(), "uploads/video_transcription")
        os.makedirs(uploads_dir, exist_ok=True)
        return upload_file(uploads_dir, file, ALLOWED_EXTENSIONS)

    def transcribe_video(self, request):
        """Transcribe video, extract screenshots, translate segments."""
        data = request.get_json(silent=True) or {}

        video_data = data.get('video', {})
        video_changed_name = video_data.get('changed_file_name')
        file_name, file_extension = os.path.splitext(video_changed_name)

        language = data.get('lang', 'he')

        uploads_dir = os.path.join(os.getcwd(), "uploads/video_transcription")
        video_path = os.path.join(uploads_dir, video_changed_name)

        try:

            result = self._get_whisper_segments(video_path, language)
            segments = result.get("segments", [])
            duration = result.get("duration", 0)

            if not segments:
                return jsonify({"error": "No segments found in transcription"}), 500

            screenshots_dir = os.path.join(os.getcwd(), "uploads/video_transcription/frame_segment")
            os.makedirs(screenshots_dir, exist_ok=True)

            final_segments = []

            for segment in segments:
                try:
                    idx = int(segment.id)
                    start = segment.start
                    end = segment.end
                    hebrew = segment.text.strip()

                    if not hebrew:
                        continue

                    screenshot_filename = f"segment_{file_name}_{idx+1:03}.jpg"
                    screenshot_path = os.path.join(screenshots_dir, screenshot_filename)
                    self._extract_screenshot_ffmpeg(video_path, start, screenshot_path)

                    final_segments.append({
                        "id": idx + 1,
                        "start": start,
                        "end": end,
                        "hebrew": hebrew,
                        # "english": english,
                        "screenshot": f"uploads/video_transcription/frame_segment/{screenshot_filename}"
                    })
                except Exception as e:
                    print(f"Error processing segment {str(e)}")
                    continue

            if not final_segments:
                return jsonify({"error": "No valid segments could be processed"}), 500

            return jsonify({"result": "success", "segments": final_segments, "video_duration": duration})

        except Exception as e:
            print(f"Error in transcribe_video: {str(e)}")
            return jsonify({"error": f"Transcription failed: {str(e)}"}), 500

    def _get_whisper_segments(self, video_path, language):
        """Get timestamped segments using OpenAI Whisper."""
        try:
            with open(video_path, "rb") as file:
                response = self.client.audio.transcriptions.create(
                    model="whisper-1",
                    file=file,
                    language=language,
                    response_format="verbose_json"
                )
            
            return { "segments": response.segments, "duration": response.duration }
        except Exception as e:
            print(f"Whisper API error: {e}")
            return {"segments": []}

    def _translate_hebrew(self, hebrew_text):
        """Translate Hebrew text to English using GPT-4."""
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "Translate Hebrew to English"},
                    {"role": "user", "content": hebrew_text}
                ]
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Translation error: {e}")
            return ""

    def _extract_screenshot_ffmpeg(self, video_path, timestamp, output_path):
        """Extract a screenshot at given timestamp using ffmpeg-python."""
        try:
            print(output_path)
            (
                ffmpeg
                .input(video_path, ss=timestamp)
                .output(output_path, vframes=1, format='image2', vcodec='mjpeg', qscale=2)
                .overwrite_output()
                .run(quiet=True)
            )
        except FFmpegError as e:
            print(f"FFmpeg error: {e.stderr.decode() if e.stderr else e}")
