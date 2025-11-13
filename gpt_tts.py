from openai import OpenAI
import pygame
import os
import time
import json

def get_system_model_from_json(json_file_path="system_info_evidence.json"):
    """Extract laptop model from system_info_evidence.json"""
    try:
        with open(json_file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
        
        model = data.get("system_info", {}).get("model", "Unknown Laptop Model")
        
        if model == "Unknown Laptop Model":
            model = data.get("system_info", {}).get("system_family", "Your Laptop")
            
        return model
        
    except Exception as e:
        print(f"Error reading JSON: {e}")
        return "Unknown Laptop"

def generate_tts_audio(client, text, output_path="laptop_assistant_voice.mp3"):
    """Generate TTS audio using OpenAI API"""
    try:
        print("Generating speech...")
        
        response = client.audio.speech.create(
            model="tts-1",
            voice="alloy",
            input=text,
            response_format="mp3"
        )
        
        with open(output_path, "wb") as f:
            f.write(response.read())
        
        return True
        
    except Exception as e:
        print(f"Error generating TTS: {e}")
        return False

def play_audio(audio_path):
    """Play audio file using pygame"""
    try:
        print("Playing voice assistant...")
        
        pygame.mixer.init()
        pygame.mixer.music.load(audio_path)
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
            
        pygame.mixer.quit()
        return True
        
    except Exception as e:
        print(f"Error playing audio: {e}")
        return False

def create_assistant_text(detected_model):
    """Create the text for the voice assistant"""
    return (
        f"Hello! I am your AI voice assistant for laptops. "
        f"I see you're using {detected_model}. "
        f"Your {detected_model} seems like a great device! "
        "I can help you explore all the features and specifications of your laptop. "
        "In which language would you prefer to talk? "
        "You can choose from English, Hindi, Marathi, Tamil, Telugu, or any other Indian language."
    )

def wait_for_system_info_file(max_wait=30):
    """Wait for system_info_evidence.json to be created with timeout"""
    print("Waiting for system information file...")
    waited = 0
    while not os.path.exists("system_info_evidence.json") and waited < max_wait:
        print(f"Waiting... {waited}s/{max_wait}s", end='\r')
        time.sleep(1)
        waited += 1
    
    if os.path.exists("system_info_evidence.json"):
        print(f"System info file found after {waited}s")
        # Additional small delay to ensure file is completely written
        time.sleep(1)
        return True
    else:
        print(f"System info file not found after {max_wait}s")
        return False

def initialize_tts_components():
    """Initialize TTS components in advance for faster execution"""
    print("Initializing TTS components...")
    
    # Initialize pygame mixer early
    try:
        pygame.mixer.init()
        print("Audio mixer initialized")
    except Exception as e:
        print(f"Audio mixer initialization failed: {e}")
    
    # Initialize OpenAI client
    try:
        client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        print("OpenAI client initialized")
        return client
    except Exception as e:
        print(f"OpenAI client initialization failed: {e}")
        return None

def cleanup_audio_file(audio_path):
    """Clean up audio file after playing"""
    try:
        if os.path.exists(audio_path):
            os.remove(audio_path)
            print("Temporary audio file cleaned up")
        return True
    except Exception as e:
        print(f"Could not delete audio file: {e}")
        return False

def create_completion_flag():
    """Create a completion flag file to signal speech-text.py to start"""
    try:
        with open("tts_completed.flag", "w") as f:
            f.write("completed")
        print("TTS completion flag created - signaling speech-text.py to start")
        return True
    except Exception as e:
        print(f"Error creating completion flag: {e}")
        return False

def main():
    """Main function - Optimized for concurrent execution"""
    print("GPT TTS ASSISTANT STARTING")
    
    # Initialize components early
    client = initialize_tts_components()
    if not client:
        print("Failed to initialize TTS components")
        return
    
    try:
        # Wait for system info file to be available
        if not wait_for_system_info_file(max_wait=30):
            print("Proceeding with default model due to file wait timeout...")
            detected_model = "your laptop"
        else:
            # Read the detected model
            detected_model = get_system_model_from_json("system_info_evidence.json")
        
        print(f"Detected Laptop Model: {detected_model}")
        
        # Generate assistant text
        text = create_assistant_text(detected_model)
        print(f"Text to speak: {text}")
        
        # Define output path
        output_path = "laptop_assistant_voice.mp3"
        
        # Generate TTS audio
        print("Generating TTS audio...")
        if generate_tts_audio(client, text, output_path):
            print("Speech generated successfully!")
            
            # Play the audio
            print("Playing voice assistant...")
            if play_audio(output_path):
                print("Audio playback completed!")
                
                # Create completion flag to signal speech-text.py
                create_completion_flag()
                
                # Cleanup
                cleanup_audio_file(output_path)
                
            else:
                print("Failed to play audio")
                # Still attempt cleanup
                cleanup_audio_file(output_path)
        else:
            print("Failed to generate TTS audio")
            
    except Exception as e:
        print(f"TTS error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Ensure pygame is properly quit
        try:
            pygame.mixer.quit()
            print("Audio system shutdown")
        except:
            pass
        
    print("GPT TTS ASSISTANT COMPLETED")

if __name__ == "__main__":
    main()