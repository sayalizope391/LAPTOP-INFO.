import os
import queue
import threading
import time
import numpy as np
import sounddevice as sd
from groq import Groq
from dotenv import load_dotenv
import wave
import json
import subprocess
import sys

# Load environment variables
load_dotenv()

class RealTimeIndianSpeechToText:
    def __init__(self):
        self.client = Groq(api_key=os.getenv('GROQ_API_KEY'))
        self.sample_rate = 16000
        self.channels = 1
        self.chunk_duration = 3  # Process every 3 seconds
        self.silence_threshold = 0.01
        self.audio_queue = queue.Queue()
        self.is_recording = False
        self.is_processing = False
        self.detected_language = None
        
        self.supported_languages = {
            'hindi': 'hi',
            'bengali': 'bn', 
            'telugu': 'te',
            'tamil': 'ta',
            'marathi': 'mr',
            'gujarati': 'gu',
            'kannada': 'kn',
            'malayalam': 'ml',
            'punjabi': 'pa',
            'odia': 'or',
            'urdu': 'ur',
            'sanskrit': 'sa',
            'assamese': 'as',
            'maithili': 'mai',
            'english': 'en'
        }
    
    def wait_for_tts_completion(self, max_wait=60):
        """Wait for gpt_tts.py to complete"""
        print("Waiting for TTS to complete...")
        waited = 0
        while not os.path.exists("tts_completed.flag") and waited < max_wait:
            print(f"Waiting for TTS completion... {waited}s/{max_wait}s", end='\r')
            time.sleep(1)
            waited += 1
        
        if os.path.exists("tts_completed.flag"):
            print(f"TTS completed detected after {waited}s")
            # Clean up flag file
            try:
                os.remove("tts_completed.flag")
            except:
                pass
            return True
        else:
            print(f"TTS completion timeout after {max_wait}s, starting anyway...")
            return False
    
    def audio_callback(self, indata, frames, time, status):
        """Callback function for audio stream"""
        if status:
            print(f"Audio status: {status}")
        
        if self.is_recording:
            # Convert to numpy array and add to queue
            audio_data = indata.copy()
            self.audio_queue.put(audio_data)
    
    def save_audio_chunk(self, audio_data, filename):
        """Save audio chunk to WAV file"""
        try:
            with wave.open(filename, 'wb') as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(2)  # 2 bytes for int16
                wf.setframerate(self.sample_rate)
                wf.writeframes((audio_data * 32767).astype(np.int16).tobytes())
            return True
        except Exception as e:
            print(f"Error saving audio: {e}")
            return False
    
    def transcribe_audio(self, audio_file_path, language=None):
        """Transcribe audio using Groq's Whisper Large v3"""
        try:
            with open(audio_file_path, "rb") as audio_file:
                params = {
                    "model": "whisper-large-v3",
                    "file": audio_file,
                    "response_format": "json",
                    "temperature": 0.0,
                }
                
                if language and language in self.supported_languages.values():
                    params["language"] = language
                
                transcription = self.client.audio.transcriptions.create(**params)
                
                return {
                    "text": transcription.text.strip(),
                    "language": getattr(transcription, 'language', 'auto'),
                    "success": True
                }
                
        except Exception as e:
            return {
                "text": "",
                "language": language if language else "auto",
                "success": False,
                "error": str(e)
            }
    
    def process_audio_chunks(self, language=None):
        """Process audio chunks from queue"""
        while self.is_processing:
            try:
                # Collect audio for chunk_duration seconds
                audio_chunks = []
                start_time = time.time()
                
                while time.time() - start_time < self.chunk_duration:
                    try:
                        chunk = self.audio_queue.get(timeout=0.1)
                        audio_chunks.append(chunk)
                    except queue.Empty:
                        continue
                
                if audio_chunks:
                    # Combine chunks
                    combined_audio = np.vstack(audio_chunks)
                    
                    # Check if audio has significant volume (not silence)
                    rms = np.sqrt(np.mean(combined_audio**2))
                    
                    if rms > self.silence_threshold:
                        # Save temporary audio file
                        temp_file = f"temp_audio_{int(time.time())}.wav"
                        if self.save_audio_chunk(combined_audio, temp_file):
                            # Transcribe
                            result = self.transcribe_audio(temp_file, language)
                            
                            if result["success"] and result["text"]:
                                lang_name = self.get_language_name(result["language"])
                                detected_text = result['text'].lower()
                                print(f"TRANSCRIPTION [{lang_name.upper()}] {result['text']}")
                                
                                # Check if language is detected in the text
                                detected_lang = self.detect_language_from_text(detected_text)
                                if detected_lang:
                                    self.detected_language = detected_lang
                                    print(f"LANGUAGE Language selected: {detected_lang.upper()}")
                                    self.stop_real_time_transcription()
                                    self.run_script_with_language(detected_lang)
                                    break
                                
                            else:
                                print(f"ERROR Transcription failed: {result.get('error', 'Unknown error')}")
                            
                            # Clean up
                            try:
                                os.remove(temp_file)
                            except:
                                pass
                    else:
                        print("SILENCE Silence detected, skipping...")
                        
            except Exception as e:
                print(f"Processing error: {e}")
                continue
    
    def detect_language_from_text(self, text):
        """Detect language from transcribed text"""
        text_lower = text.lower()
        
        language_mapping = {
            'english': 'en',
            'hindi': 'hi',
            'marathi': 'mr',
            'tamil': 'ta',
            'telugu': 'te',
            'kannada': 'kn',
            'bengali': 'bn',
            'gujarati': 'gu',
            'malayalam': 'ml',
            'punjabi': 'pa'
        }
        
        for lang_name, lang_code in language_mapping.items():
            if lang_name in text_lower:
                return lang_code
        
        # Check for partial matches
        if 'eng' in text_lower or 'angrezi' in text_lower:
            return 'en'
        elif 'hin' in text_lower:
            return 'hi'
        elif 'mar' in text_lower:
            return 'mr'
        elif 'tam' in text_lower:
            return 'ta'
        elif 'tel' in text_lower:
            return 'te'
        elif 'kan' in text_lower:
            return 'kn'
        elif 'guj' in text_lower:
            return 'gu'
        elif 'ben' in text_lower:
            return 'bn'
        elif 'mal' in text_lower:
            return 'ml'
        elif 'pun' in text_lower:
            return 'pa'
        
        return None
    
    def get_language_name(self, language_code):
        """Get language name from code"""
        for name, code in self.supported_languages.items():
            if code == language_code:
                return name
        return language_code
    
    def list_supported_languages(self):
        """Display supported Indian languages"""
        print("INFO Supported Indian Languages:")
        for language, code in self.supported_languages.items():
            print(f"  {language.title():<12} : {code}")
    
    def run_script_with_language(self, language_code):
        """Set language environment variable but don't run script.py"""
        print(f"LANGUAGE Language selected: {language_code.upper()}")
        # Set environment variable for script.py to use later
        os.environ['SELECTED_LANGUAGE'] = language_code
        print(f"INFO Language '{language_code}' set for specifications output")
        print("INFO script.py will be executed separately with the selected language")
    
    def start_real_time_transcription(self, language=None):
        """Start real-time speech-to-text"""
        print("STARTING Real-Time Speech-to-Text...")
        print("   Please speak your preferred language (e.g., 'English', 'Hindi', 'Marathi')")
        print("   Press Ctrl+C to stop")
        
        self.is_recording = True
        self.is_processing = True
        
        # Start processing thread
        processing_thread = threading.Thread(
            target=self.process_audio_chunks, 
            args=(language,),
            daemon=True
        )
        processing_thread.start()
        
        try:
            # Start audio stream
            with sd.InputStream(
                callback=self.audio_callback,
                channels=self.channels,
                samplerate=self.sample_rate,
                blocksize=int(self.sample_rate * 0.1),  # 100ms blocks
                dtype='float32'
            ):
                while self.is_recording:
                    time.sleep(0.1)
                    
        except KeyboardInterrupt:
            print("STOPPING Stopping real-time transcription...")
        except Exception as e:
            print(f"ERROR Audio stream error: {e}")
        finally:
            self.stop_real_time_transcription()
    
    def stop_real_time_transcription(self):
        """Stop real-time transcription"""
        self.is_recording = False
        self.is_processing = False
        print("SUCCESS Real-time transcription stopped")

def setup_windows_encoding():
    """Setup Windows console encoding to handle UTF-8"""
    import platform
    if platform.system() == "Windows":
        try:
            # Set console output to UTF-8
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='ignore')
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='ignore')
        except:
            pass

def main():
    # Setup Windows encoding first
    setup_windows_encoding()
    
    stt = RealTimeIndianSpeechToText()
    
    print("LANGUAGE SELECTION FOR LAPTOP SPECIFICATIONS")
    
    # Wait for TTS to complete first
    if stt.wait_for_tts_completion():
        print("TTS completed successfully! Ready for language selection.")
    else:
        print("Proceeding with language selection...")
    
    print("Please speak your preferred language when prompted")
    print("Supported: English, Hindi, Marathi, Tamil, Telugu, Kannada, etc.")
    print("Example: Say 'English', 'Hindi', 'Marathi', etc.")
    
    # Auto-start transcription with language detection
    stt.start_real_time_transcription()

if __name__ == "__main__":
    main()