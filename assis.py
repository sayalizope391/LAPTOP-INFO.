import os
import queue
import threading
import time
import numpy as np
import sounddevice as sd
from groq import Groq
from openai import OpenAI
from dotenv import load_dotenv
import wave
import io
import pygame
import tempfile
import json
import sys

# Load environment variables
load_dotenv()

class UltraLowLatencyVoiceAssistant:
    def __init__(self):
        # Initialize clients
        self.groq_client = Groq(api_key=os.getenv('GROQ_API_KEY'))
        self.openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        
        # Audio settings
        self.sample_rate = 16000
        self.channels = 1
        self.chunk_size = 256
        self.silence_threshold = 0.02
        self.voice_activity_threshold = 0.025
        self.audio_queue = queue.Queue(maxsize=100)
        self.is_recording = False
        self.is_processing = False
        self.is_speaking = False
        
        # Initialize pygame
        pygame.mixer.init(frequency=24000, size=-16, channels=1, buffer=128)
        
        # Voice settings
        self.tts_voice = "alloy"
        
        # Performance tracking
        self.processing_active = False
        self.conversation_context = []
        
        self.supported_languages = {'hindi': 'hi', 'english': 'en'}
        
        # Load laptop specifications
        self.laptop_specs = self.load_laptop_specifications()
        
        # System prompt
        self.system_prompt = self.create_system_prompt()

    def load_laptop_specifications(self):
        """Load laptop specifications from JSON file"""
        try:
            with open('laptop_specifications.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                print("SUCCESS: Laptop specifications loaded successfully!")
                return data
        except Exception as e:
            print(f"ERROR: Error loading laptop specifications: {e}")
            return {"laptop_model": "Unknown", "specifications": {}}

    def create_system_prompt(self):
        """Create system prompt with laptop specifications"""
        model = self.laptop_specs.get("laptop_model", "Unknown Laptop")
        specs = self.laptop_specs.get("specifications", {})
        
        prompt = f"""You are a helpful laptop assistant specializing in the {model}. 

LAPTOP SPECIFICATIONS:
- Model: {model}
- Use Type: {specs.get('uses_type', 'Unknown')}
- Processor: {specs.get('cpu', 'Unknown')}
- RAM: {specs.get('ram', 'Unknown')}
- Storage: {specs.get('storage', 'Unknown')}
- Graphics: {specs.get('gpu', 'Unknown')}
- Display: {specs.get('screen', 'Unknown')}
- Battery: {specs.get('battery', 'Unknown')}
- Weight: {specs.get('weight', 'Unknown')}
- Price: {specs.get('price', 'Unknown')}
- Release Year: {specs.get('release_year', 'Unknown')}
- Operating System: {specs.get('operating_system', 'Unknown')}
- Connectivity: {specs.get('connectivity', 'Unknown')}

INSTRUCTIONS:
1. Answer questions specifically about this laptop model
2. Be concise and helpful (1-2 sentences max)
3. Focus on specifications, performance, and usage tips
4. If asked about unrelated topics, gently steer back to laptop discussion
5. Use friendly, professional tone

Respond in 1 short sentence. Be concise."""
        
        return prompt

    def audio_callback(self, indata, frames, time, status):
        """Direct audio processing with immediate queueing"""
        if self.is_recording and not self.is_speaking and not self.processing_active:
            self.audio_queue.put(indata.copy())

    def process_audio_stream(self, language=None):
        """Continuous audio processing with improved voice activity detection"""
        silence_frames = 0
        voice_detected = False
        audio_chunks = []
        consecutive_voice_frames = 0
        
        print("LISTENING... (Speak now)")
        
        while self.is_processing:
            try:
                # Get audio chunk with minimal timeout
                chunk = self.audio_queue.get(timeout=0.05)
                audio_chunks.append(chunk)
                
                # Calculate volume for current chunk
                current_volume = np.sqrt(np.mean(chunk**2))
                
                # Improved voice activity detection
                if current_volume > self.voice_activity_threshold:
                    if not voice_detected:
                        consecutive_voice_frames += 1
                        if consecutive_voice_frames >= 2:
                            voice_detected = True
                            silence_frames = 0
                            print("VOICE detected - recording...")
                    else:
                        silence_frames = 0
                        consecutive_voice_frames = 0
                else:
                    if voice_detected:
                        silence_frames += 1
                    consecutive_voice_frames = 0
                
                # End of speech detection (0.6 seconds of silence)
                if voice_detected and silence_frames > 6:
                    print("PROCESSING speech...")
                    self.processing_active = True
                    
                    # Combine all recorded chunks
                    if audio_chunks:
                        combined_audio = np.vstack(audio_chunks)
                        # Process in separate thread to avoid blocking
                        processing_thread = threading.Thread(
                            target=self.process_audio_chunk, 
                            args=(combined_audio, language),
                            daemon=True
                        )
                        processing_thread.start()
                    
                    # Reset for next utterance
                    audio_chunks = []
                    voice_detected = False
                    silence_frames = 0
                    consecutive_voice_frames = 0
                    print("LISTENING...")
                
                # Limit buffer size to prevent memory issues
                if len(audio_chunks) > 80:  # About 4 seconds max
                    audio_chunks = audio_chunks[-40:]
                    
            except queue.Empty:
                if voice_detected and audio_chunks:
                    silence_frames += 1
                    if silence_frames > 8:
                        self.processing_active = True
                        combined_audio = np.vstack(audio_chunks)
                        processing_thread = threading.Thread(
                            target=self.process_audio_chunk, 
                            args=(combined_audio, language),
                            daemon=True
                        )
                        processing_thread.start()
                        audio_chunks = []
                        voice_detected = False
                        print("LISTENING...")
                continue
            except Exception as e:
                print(f"Stream error: {e}")
                continue

    def process_audio_chunk(self, audio_data, language):
        """Ultra-fast processing pipeline"""
        start_time = time.time()
        
        try:
            # Save audio directly to memory buffer - optimized
            audio_buffer = io.BytesIO()
            audio_int16 = (audio_data * 32767).astype(np.int16)
            
            with wave.open(audio_buffer, 'wb') as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(2)
                wf.setframerate(self.sample_rate)
                wf.writeframes(audio_int16.tobytes())
            
            audio_buffer.seek(0)
            
            # Fast transcription
            stt_start = time.time()
            try:
                transcription = self.groq_client.audio.transcriptions.create(
                    model="whisper-large-v3",
                    file=("audio.wav", audio_buffer.read(), "audio/wav"),
                    response_format="json",
                    temperature=0.0,
                    language=language
                )
            except Exception as e:
                print(f"STT error: {e}")
                self.processing_active = False
                return
                
            stt_time = time.time() - stt_start
            
            user_text = transcription.text.strip()
            if not user_text or len(user_text) < 2:
                self.processing_active = False
                return
                
            print(f"USER: {user_text} [STT: {stt_time:.1f}s]")
            
            # Ultra-fast AI response with context
            ai_start = time.time()
            
            # Maintain minimal context
            self.conversation_context.append({"role": "user", "content": user_text})
            if len(self.conversation_context) > 4:
                self.conversation_context = self.conversation_context[-4:]
            
            messages = [{"role": "system", "content": self.system_prompt}] + self.conversation_context
            
            try:
                response = self.openai_client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=messages,
                    max_tokens=50,
                    temperature=0.7
                )
            except Exception as e:
                print(f"AI error: {e}")
                self.processing_active = False
                return
                
            ai_time = time.time() - ai_start
            
            ai_text = response.choices[0].message.content.strip()
            print(f"ASSISTANT: {ai_text} [AI: {ai_time:.1f}s]")
            
            # Add to context
            self.conversation_context.append({"role": "assistant", "content": ai_text})
            
            # Fast TTS with streaming
            tts_start = time.time()
            try:
                tts_response = self.openai_client.audio.speech.create(
                    model="tts-1",
                    voice=self.tts_voice,
                    input=ai_text[:120],
                    speed=1.3
                )
                
                # Stream directly to playback
                audio_data = io.BytesIO()
                for chunk in tts_response.iter_bytes(chunk_size=512):
                    audio_data.write(chunk)
                audio_data.seek(0)
                
                self.is_speaking = True
                pygame.mixer.music.load(audio_data)
                pygame.mixer.music.play()
                
                tts_time = time.time() - tts_start
                total_time = time.time() - start_time
                
                print(f"PLAYING... [TTS: {tts_time:.1f}s, Total: {total_time:.1f}s]")
                
                # Non-blocking wait for playback
                while pygame.mixer.music.get_busy():
                    time.sleep(0.005)
                    
            except Exception as e:
                print(f"TTS error: {e}")
                
            self.is_speaking = False
            self.processing_active = False
            
        except Exception as e:
            print(f"ERROR: Processing error: {e}")
            self.processing_active = False
            self.is_speaking = False

    def start_welcome_message(self):
        """Play welcome message asking if there are any queries"""
        welcome_text = "Hello! I am your TechSpecs AI assistant. I can help you explore your laptop specifications. What would you like to know about your device?"
        
        try:
            print("PLAYING welcome message...")
            tts_response = self.openai_client.audio.speech.create(
                model="tts-1",
                voice=self.tts_voice,
                input=welcome_text,
                speed=1.2
            )
            
            audio_data = io.BytesIO()
            for chunk in tts_response.iter_bytes(chunk_size=512):
                audio_data.write(chunk)
            audio_data.seek(0)
            
            self.is_speaking = True
            pygame.mixer.music.load(audio_data)
            pygame.mixer.music.play()
            
            while pygame.mixer.music.get_busy():
                time.sleep(0.005)
                
            self.is_speaking = False
            print("SUCCESS: Welcome message completed")
            
        except Exception as e:
            print(f"ERROR: Welcome message error: {e}")

    def start_real_time_assistant(self, language=None):
        """Start ultra-low latency assistant with welcome message"""
        print("STARTING LAPTOP SPECIFICATIONS ASSISTANT")
        print(f"MODEL: {self.laptop_specs.get('laptop_model', 'Unknown')}")
        print("I can answer questions about your laptop's specifications!")
        print("Press Ctrl+C to stop")
        
        # First play the welcome message
        self.start_welcome_message()
        
        # Then start the assistant
        self.is_recording = True
        self.is_processing = True
        
        # Clear queue
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except:
                pass
        
        # Start processing thread
        processing_thread = threading.Thread(
            target=self.process_audio_stream, 
            args=(language,),
            daemon=True
        )
        processing_thread.start()
        
        try:
            # Minimal latency audio stream
            with sd.InputStream(
                callback=self.audio_callback,
                channels=self.channels,
                samplerate=self.sample_rate,
                blocksize=self.chunk_size,
                dtype='float32',
                latency='low'
            ):
                while self.is_recording:
                    time.sleep(0.1)
                    
        except KeyboardInterrupt:
            print("STOPPING assistant...")
        except Exception as e:
            print(f"ERROR: {e}")
        finally:
            self.stop_real_time_assistant()

    def stop_real_time_assistant(self):
        """Instant stop"""
        self.is_recording = False
        self.is_processing = False
        self.is_speaking = False
        self.processing_active = False
        print("SUCCESS: Assistant stopped")

def auto_start_assistant():
    """Automatically start the assistant after laptop specifications"""
    print("LAPTOP QUERY ASSISTANT STARTING AUTOMATICALLY")
    
    assistant = UltraLowLatencyVoiceAssistant()
    
    # Auto-detect language from environment or use English as default
    language = os.environ.get('SELECTED_LANGUAGE', 'en')
    print(f"LANGUAGE: {language}")
    
    # Start the assistant automatically
    assistant.start_real_time_assistant(language=language)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--auto":
        auto_start_assistant()
    else:
        # For manual testing
        assistant = UltraLowLatencyVoiceAssistant()
        assistant.start_real_time_assistant()