import json
import requests
from openai import OpenAI
import os
import time

class LaptopSpecsResearcher:
    def __init__(self, api_key):
        self.client = OpenAI(api_key=api_key)
        self.laptop_model = None
        self.specifications = {}
        
    def load_laptop_model_from_json(self, json_file_path="system_info_evidence.json"):
        """Load laptop model from JSON file"""
        try:
            with open(json_file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
            
            self.laptop_model = data.get("system_info", {}).get("model", "").strip()
            
            if not self.laptop_model or self.laptop_model in ["Unknown Laptop Model", "Unknown Model"]:
                self.laptop_model = data.get("system_info", {}).get("system_family", "").strip()
            
            if not self.laptop_model:
                print("No valid laptop model found in JSON")
                return False
                
            print(f"Researching: {self.laptop_model}")
            return True
            
        except Exception as e:
            print(f"Error loading JSON: {e}")
            return False
    
    def research_laptop_specs(self):
        """Use GPT to research laptop specifications"""
        if not self.laptop_model:
            return False
        
        print("Researching laptop specifications...")
        
        prompt = f"""
        Research the laptop model: {self.laptop_model}
        
        Provide specifications in JSON format:
        {{
            "uses_type": "e.g., Business, Gaming, Student",
            "battery": "battery life and type",
            "ram": "RAM size and type",
            "gpu": "Graphics card details",
            "cpu": "Processor specifications",
            "storage": "Storage type and capacity",
            "screen": "Screen size and resolution",
            "weight": "Weight with unit",
            "price": "Price range in INR",
            "release_year": "Year of release",
            "operating_system": "Pre-installed OS",
            "connectivity": "Ports and connectivity"
        }}
        
        IMPORTANT: Use only ASCII characters, no special Unicode characters.
        Return ONLY valid JSON.
        """
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a technical research assistant. Provide accurate laptop specifications in JSON format using only ASCII characters."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1500
            )
            
            content = response.choices[0].message.content.strip()
            
            # Clean response
            if content.startswith('```json'):
                content = content[7:]
            if content.endswith('```'):
                content = content[:-3]
            content = content.strip()
            
            self.specifications = json.loads(content)
            print("Specifications research completed")
            return True
            
        except Exception as e:
            print(f"Research failed: {e}")
            return False
    
    def save_specifications_to_json(self, output_file="laptop_specifications.json"):
        """Save specifications to JSON file"""
        try:
            output_data = {
                "laptop_model": self.laptop_model,
                "specifications": self.specifications,
                "research_timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            
            print(f"Specifications saved to: {output_file}")
            return True
            
        except Exception as e:
            print(f"Error saving specifications: {e}")
            return False
    
    def safe_print_specifications(self):
        """Safely print specifications without Unicode encoding errors"""
        if not self.specifications:
            return
        
        print("SPECIFICATIONS: {self.laptop_model}")
        
        for key, value in self.specifications.items():
            if value and value != "Not available":
                # Safely encode the value to handle any Unicode characters
                try:
                    safe_key = key.replace('_', ' ').title()
                    safe_value = str(value).encode('ascii', 'ignore').decode('ascii')
                    print(f" - {safe_key}: {safe_value}")
                except UnicodeEncodeError:
                    # If there's still an encoding issue, use a basic representation
                    safe_key = key.replace('_', ' ').title()
                    print(f" - {safe_key}: [Information available - check JSON file for details]")
    
    def display_specifications_safe(self):
        """Alternative safe display method"""
        if not self.specifications:
            return
        
        print("SPECIFICATIONS: {self.laptop_model}")
        
        # Common specification keys
        spec_keys = [
            "uses_type", "battery", "ram", "gpu", "cpu", 
            "storage", "screen", "weight", "price", "release_year",
            "operating_system", "connectivity"
        ]
        
        for key in spec_keys:
            if key in self.specifications and self.specifications[key]:
                value = self.specifications[key]
                # Convert to string and remove any problematic characters
                safe_value = str(value)
                # Remove or replace problematic Unicode characters
                safe_value = safe_value.encode('ascii', 'ignore').decode('ascii')
                if safe_value.strip():  # Only print if there's content after cleaning
                    display_key = key.replace('_', ' ').title()
                    print(f" - {display_key}: {safe_value}")
    
    def run_research(self):
        """Run the complete research process"""
        print("Starting Laptop Specifications Research...")
        
        if self.load_laptop_model_from_json():
            if self.research_laptop_specs():
                # Use safe display method
                self.display_specifications_safe()
                self.save_specifications_to_json()
                print("Research completed successfully!")
                return True
        
        return False

def setup_environment():
    """Set up environment for Windows compatibility"""
    # Set environment variable to force UTF-8 encoding
    import os
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    
    # Try to set console encoding to UTF-8
    try:
        import sys
        if sys.stdout.encoding != 'utf-8':
            sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

def main():
    """Main function"""
    # Setup environment first
    setup_environment()
    
    print("Laptop Specifications Researcher Starting...")
    
    # Get API key from environment
    API_KEY = os.getenv('OPENAI_API_KEY')
    if not API_KEY:
        print("ERROR: OPENAI_API_KEY not found in environment variables")
        return
    
    researcher = LaptopSpecsResearcher(API_KEY)
    success = researcher.run_research()
    
    if success:
        print("Research completed!")
    else:
        print("Research failed!")

if __name__ == "__main__":
    main()