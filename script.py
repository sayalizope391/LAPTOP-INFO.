from openai import OpenAI
import pygame
import os
import time
import json

def get_laptop_specifications_from_json(json_file_path="laptop_specifications.json"):
    """Extract laptop specifications"""
    try:
        with open(json_file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
        
        model = data["laptop_model"]
        specs = data["specifications"]
        
        return model, specs
        
    except Exception as e:
        print(f"Error reading specifications: {e}")
        return "Unknown Laptop", {}

def create_specifications_text(model, specs, language_code='en'):
    """Create specifications text in the selected language"""
    
    # Language-specific templates
    templates = {
        'en': """
The {model} is a powerful business laptop released in {release_year} featuring {cpu} with integrated {gpu} for smooth performance.
It supports {ram} memory and {storage} storage, ensuring fast multitasking and ample space for all your files.
The device boasts a crisp {screen} display that delivers excellent visual clarity for work and presentations.
Weighing just {weight}, this laptop offers exceptional portability for professionals who are always on the move.
Powering the system is a reliable {battery} that provides extended usage time for uninterrupted productivity.
It comes pre-installed with {operating_system}, offering robust security features and business-friendly functionality.
Connectivity is comprehensive with ports including {connectivity}, ensuring compatibility with various peripherals and networks.
Priced between {price}, this laptop represents outstanding value for business users seeking reliability and performance.
        """,
        
        'hi': """
{model} ek shaktishali business laptop hai jo {release_year} mein release kiya gaya, jismein {cpu} aur integrated {gpu} hai smooth performance ke liye.
Yeh {ram} memory aur {storage} storage ko support karta hai, jo fast multitasking aur aapki sabhi files ke liye paryapt sthan sunishchit karta hai.
Device mein ek crisp {screen} display hai jo kaam aur presentations ke liye utkrisht visual clarity pradan karta hai.
Sirf {weight} vajan ke sath, yeh laptop hamesha chalne-firne wale professionals ke liye asadharan portability pradan karta hai.
System ko power dene ke liye ek vishwasniya {battery} hai jo abadhit utpadakt a ke liye vistarit upyog samay pradan karti hai.
Yeh {operating_system} ke sath pre-installed aata hai, jo majboot suraksha features aur business-friendly functionality pradan karta hai.
Connectivity {connectivity} ports ke sath vyapak hai, jo vividh peripherals aur networks ke sath compatibility sunishchit karti hai.
{price} ki kimmat mein, yeh laptop vishwasniyata aur performance ki talash karne wale vyavasayik upayogakartaon ke liye utkrisht mooly ka pratinidhitv karta hai.
        """
    }
    
    # Default to English if language not supported
    template = templates.get(language_code, templates['en'])
    
    # Fill in the template with specifications
    formatted_text = template.format(
        model=model,
        release_year=specs.get('release_year', 'Unknown'),
        cpu=specs.get('cpu', 'Unknown Processor'),
        gpu=specs.get('gpu', 'Integrated Graphics'),
        ram=specs.get('ram', 'Unknown'),
        storage=specs.get('storage', 'Unknown'),
        screen=specs.get('screen', 'Unknown'),
        weight=specs.get('weight', 'Unknown'),
        battery=specs.get('battery', 'Unknown'),
        operating_system=specs.get('operating_system', 'Unknown OS'),
        connectivity=specs.get('connectivity', 'Standard ports'),
        price=specs.get('price', 'Unknown')
    )
    
    return formatted_text.strip()

def generate_tts_audio(client, text, output_path="laptop_specs_voice.mp3"):
    """Generate TTS audio using OpenAI API"""
    try:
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
        print(f"TTS Error: {e}")
        return False

def play_audio(audio_path):
    """Play audio file using pygame"""
    try:
        pygame.mixer.init()
        pygame.mixer.music.load(audio_path)
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
            
        pygame.mixer.quit()
        return True
        
    except Exception as e:
        print(f"Audio Error: {e}")
        return False

def get_selected_language():
    """Get the selected language from environment variable"""
    language_code = os.environ.get('SELECTED_LANGUAGE', 'en')
    
    language_names = {
        'en': 'English',
        'hi': 'Hindi',
        'mr': 'Marathi',
        'ta': 'Tamil',
        'te': 'Telugu',
        'kn': 'Kannada'
    }
    
    return language_code, language_names.get(language_code, 'English')

def main():
    """Main function - Multi-language support"""
    print("Starting Laptop Specifications Reader...")
    
    # Get selected language
    language_code, language_name = get_selected_language()
    print(f"Selected Language: {language_name}")
    
    # Initialize quickly
    try:
        client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        pygame.mixer.init()
    except Exception as e:
        print(f"Initialization failed: {e}")
        return
    
    try:
        # Check if file exists
        if not os.path.exists("laptop_specifications.json"):
            print("Specifications file not found.")
            return
        
        # Get laptop specifications
        model, specs = get_laptop_specifications_from_json()
        print(f"Laptop Model: {model}")
        
        # Create text in selected language
        paragraph_text = create_specifications_text(model, specs, language_code)
        print(f"Speaking specifications in {language_name}...")
        print(f"Text: {paragraph_text}")
        
        # Generate and play audio quickly
        output_path = "laptop_specs_voice.mp3"
        
        if generate_tts_audio(client, paragraph_text, output_path):
            play_audio(output_path)
            
            # Cleanup
            if os.path.exists(output_path):
                os.remove(output_path)
                
    except Exception as e:
        print(f"Error: {e}")
    
    finally:
        try:
            pygame.mixer.quit()
        except:
            pass

if __name__ == "__main__":
    main()