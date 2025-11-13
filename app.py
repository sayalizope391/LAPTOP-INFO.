from flask import Flask, render_template, jsonify, request, session
import subprocess
import threading
import os
import json
import time
from datetime import datetime
import logging

app = Flask(__name__)
app.secret_key = 'techspecs-pro-secret-key-2024'
app.config['SESSION_TYPE'] = 'filesystem'

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PipelineManager:
    def __init__(self):
        self.is_running = False
        self.current_stage = "idle"
        self.laptop_data = None
        self.conversation_history = []
        self.initialized = False
    
    def initialize(self):
        """Initialize the pipeline manager"""
        if not self.initialized:
            self.load_laptop_data()
            self.initialized = True
    
    def load_laptop_data(self):
        """Load laptop specifications from JSON file"""
        try:
            if os.path.exists('laptop_specifications.json'):
                with open('laptop_specifications.json', 'r', encoding='utf-8') as f:
                    self.laptop_data = json.load(f)
                    logger.info("Laptop data loaded successfully")
                    return True
            else:
                logger.warning("laptop_specifications.json not found")
                return False
        except Exception as e:
            logger.error(f"Error loading laptop data: {e}")
            return False
    
    def run_pipeline(self):
        """Run the complete AI pipeline"""
        if self.is_running:
            return False
        
        self.is_running = True
        self.current_stage = "starting"
        self.conversation_history.append({
            "timestamp": datetime.now().isoformat(),
            "type": "system",
            "message": "Starting laptop detection pipeline..."
        })
        
        def pipeline_thread():
            try:
                logger.info("Starting AI pipeline...")
                
                # Stage 1: Run system_info.py directly (bypasses stare detection)
                self.current_stage = "system_info"
                self.conversation_history.append({
                    "timestamp": datetime.now().isoformat(),
                    "type": "system", 
                    "message": "Collecting system information and specifications..."
                })
                
                logger.info("Running system_info.py...")
                result = subprocess.run(
                    ['python', 'system_info.py'], 
                    capture_output=True, 
                    text=True, 
                    timeout=300,
                    cwd=os.path.dirname(os.path.abspath(__file__))
                )
                
                if result.returncode == 0:
                    logger.info("System info completed successfully")
                    self.conversation_history.append({
                        "timestamp": datetime.now().isoformat(),
                        "type": "system",
                        "message": "System information collected! Loading specifications..."
                    })
                    
                    # Load the generated data
                    if self.load_laptop_data():
                        self.current_stage = "completed"
                        self.conversation_history.append({
                            "timestamp": datetime.now().isoformat(),
                            "type": "success",
                            "message": f"Laptop specifications loaded successfully! Detected: {self.laptop_data.get('laptop_model', 'Unknown')}"
                        })
                        
                        # Auto-start the voice assistant after successful detection
                        time.sleep(2)
                        self.start_voice_assistant()
                        
                    else:
                        self.current_stage = "error"
                        self.conversation_history.append({
                            "timestamp": datetime.now().isoformat(),
                            "type": "error",
                            "message": "Failed to load laptop specifications"
                        })
                else:
                    self.current_stage = "error"
                    error_msg = result.stderr if result.stderr else "Unknown error"
                    logger.error(f"Pipeline failed: {error_msg}")
                    self.conversation_history.append({
                        "timestamp": datetime.now().isoformat(),
                        "type": "error",
                        "message": f"Detection failed: {error_msg}"
                    })
                
            except subprocess.TimeoutExpired:
                self.current_stage = "error"
                logger.error("Pipeline timeout")
                self.conversation_history.append({
                    "timestamp": datetime.now().isoformat(),
                    "type": "error",
                    "message": "Pipeline timeout - taking too long"
                })
            except Exception as e:
                self.current_stage = "error"
                logger.error(f"Pipeline error: {e}")
                self.conversation_history.append({
                    "timestamp": datetime.now().isoformat(),
                    "type": "error",
                    "message": f"Pipeline error: {str(e)}"
                })
            finally:
                self.is_running = False
        
        thread = threading.Thread(target=pipeline_thread, daemon=True)
        thread.start()
        return True
    
    def start_voice_assistant(self):
        """Start the voice assistant separately"""
        try:
            if not self.laptop_data:
                return False, "No laptop data available. Please run detection first."
                
            logger.info("Starting voice assistant...")
            # Run assis.py in a separate process
            process = subprocess.Popen(
                ['python', 'assis.py', '--auto'],
                cwd=os.path.dirname(os.path.abspath(__file__))
            )
            self.conversation_history.append({
                "timestamp": datetime.now().isoformat(),
                "type": "system",
                "message": "Voice assistant started! You can now ask questions about your laptop."
            })
            return True, "Voice assistant started successfully!"
        except Exception as e:
            logger.error(f"Error starting assistant: {e}")
            return False, f"Failed to start assistant: {str(e)}"

# Global pipeline manager
pipeline_manager = PipelineManager()

@app.route('/')
def index():
    # Initialize on first request
    if not pipeline_manager.initialized:
        pipeline_manager.initialize()
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    """Get current pipeline status"""
    return jsonify({
        'is_running': pipeline_manager.is_running,
        'current_stage': pipeline_manager.current_stage,
        'laptop_data': pipeline_manager.laptop_data,
        'conversation_history': pipeline_manager.conversation_history[-10:]  # Last 10 messages
    })

@app.route('/api/start-pipeline', methods=['POST'])
def start_pipeline():
    """Start the AI pipeline"""
    if pipeline_manager.is_running:
        return jsonify({'success': False, 'message': 'Pipeline already running'})
    
    success = pipeline_manager.run_pipeline()
    if success:
        return jsonify({'success': True, 'message': 'Pipeline started successfully'})
    else:
        return jsonify({'success': False, 'message': 'Failed to start pipeline'})

@app.route('/api/start-assistant', methods=['POST'])
def start_assistant():
    """Start the voice assistant"""
    success, message = pipeline_manager.start_voice_assistant()
    return jsonify({'success': success, 'message': message})

@app.route('/api/laptop-data')
def get_laptop_data():
    """Get laptop specifications data"""
    if pipeline_manager.laptop_data:
        return jsonify(pipeline_manager.laptop_data)
    else:
        return jsonify({'error': 'No data available. Please run detection first.'})

@app.route('/api/voice-command', methods=['POST'])
def process_voice_command():
    """Process voice commands from the UI"""
    data = request.json
    command = data.get('command', '').lower()
    
    response = generate_voice_response(command, pipeline_manager.laptop_data)
    
    # Add to conversation history
    pipeline_manager.conversation_history.extend([
        {
            "timestamp": datetime.now().isoformat(),
            "type": "user",
            "message": command
        },
        {
            "timestamp": datetime.now().isoformat(),
            "type": "assistant", 
            "message": response
        }
    ])
    
    return jsonify({'response': response})

def generate_voice_response(command, laptop_data):
    """Generate response for voice commands"""
    if not laptop_data:
        return "I don't have laptop specifications data yet. Please run the detection pipeline first by clicking 'Start Detection'."
    
    specs = laptop_data.get('specifications', {})
    model = laptop_data.get('laptop_model', 'Unknown laptop')
    
    if any(word in command for word in ['spec', 'configuration', 'hardware', 'configuration']):
        return f"This {model} features {specs.get('cpu', 'an Intel processor')} with {specs.get('ram', '8GB RAM')} and {specs.get('storage', '256GB SSD')} storage. It has {specs.get('gpu', 'integrated graphics')}."
    
    elif any(word in command for word in ['price', 'cost', 'expensive', 'how much']):
        return f"The price range is {specs.get('price', 'not specified')}."
    
    elif any(word in command for word in ['battery', 'power', 'charge', 'backup']):
        return f"The battery is {specs.get('battery', 'a standard battery')}."
    
    elif any(word in command for word in ['weight', 'heavy', 'light', 'portable']):
        return f"It weighs {specs.get('weight', 'about 1.5kg')}, making it quite portable."
    
    elif any(word in command for word in ['screen', 'display', 'monitor', 'resolution']):
        return f"The display is {specs.get('screen', 'a 14-inch screen')} with good clarity."
    
    elif any(word in command for word in ['ram', 'memory']):
        return f"It has {specs.get('ram', '8GB of RAM')} for smooth multitasking."
    
    elif any(word in command for word in ['storage', 'ssd', 'hard disk']):
        return f"Storage includes {specs.get('storage', 'a 256GB SSD')} for fast performance."
    
    elif any(word in command for word in ['processor', 'cpu', 'intel', 'amd']):
        return f"It's powered by {specs.get('cpu', 'a capable processor')}."
    
    elif any(word in command for word in ['hello', 'hi', 'hey']):
        return f"Hello! I can tell you about this {model}'s specifications. What would you like to know?"
    
    elif any(word in command for word in ['thank', 'thanks']):
        return "You're welcome! Is there anything else you'd like to know about your laptop?"
    
    else:
        return f"I can tell you about this {model}'s specifications, price, battery, weight, display, RAM, storage, or processor. What would you like to know?"

# Initialize the pipeline manager when the app starts
pipeline_manager.initialize()

if __name__ == '__main__':
    print("Starting TechSpecs Pro Flask Server...")
    print("Access the application at: http://localhost:5000")
    app.run(debug=False, host='0.0.0.0', port=5000)  # Set debug=False to avoid reloader issues