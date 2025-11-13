from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import json
import platform
import sys
import subprocess
import os
import time
import concurrent.futures

def setup_selenium():
    """Setup Selenium with error handling"""
    try:
        options = Options()
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--headless=new")
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return driver
    except Exception as e:
        print(f"Selenium setup failed: {e}")
        return None

def get_laptop_model_from_apis():
    """Try to get laptop model using system information"""
    model_info = {}
    try:
        model_info['platform_node'] = platform.node()
        model_info['platform_machine'] = platform.machine()
        model_info['system'] = platform.system()
        model_info['processor'] = platform.processor()

        if platform.system() == "Windows":
            try:
                import wmi
                c = wmi.WMI()
                for computer in c.Win32_ComputerSystem():
                    model_info['manufacturer'] = computer.Manufacturer
                    model_info['model'] = computer.Model
                    if hasattr(computer, 'SystemFamily'):
                        model_info['system_family'] = computer.SystemFamily
            except ImportError:
                model_info['wmi_note'] = "Install 'pip install wmi' for better detection"
            except Exception as e:
                model_info['wmi_error'] = str(e)
    except Exception as e:
        model_info['error'] = str(e)
    return model_info

def get_browser_hardware_info():
    """Get minimal hardware information via browser"""
    driver = setup_selenium()
    if not driver:
        return {"error": "Failed to initialize browser"}
    
    hardware_info = {}
    try:
        driver.get("about:blank")
        hardware_info = driver.execute_script("""
        return {
            userAgent: navigator.userAgent,
            platform: navigator.platform,
            hardwareConcurrency: navigator.hardwareConcurrency || null,
            deviceMemory: navigator.deviceMemory || null
        };
        """)
    except Exception as e:
        hardware_info['error'] = str(e)
    finally:
        driver.quit()

    return hardware_info

def identify_laptop_model(hardware_info, system_info):
    """Identify laptop model and evidence source"""
    results = {"evidence": []}

    model = system_info.get('model')
    manufacturer = system_info.get('manufacturer')

    if model or manufacturer:
        info_str = f"{manufacturer or ''} {model or ''}".strip()
        results["evidence"].append(("System Info", info_str))
    else:
        results["evidence"].append(("System Info", "Not Available"))

    return results

def run_script_with_timeout(script_path, timeout=120):
    """Run a single script with timeout handling"""
    if not os.path.exists(script_path):
        print(f"Missing: {script_path}")
        return False
    
    print(f"--- Starting {script_path} ---")
    
    try:
        result = subprocess.run(
            [sys.executable, script_path], 
            capture_output=True, 
            text=True, 
            timeout=timeout,
            encoding='utf-8',
            errors='ignore'
        )
        
        if result.returncode == 0:
            print(f"SUCCESS: {script_path} completed")
            if result.stdout.strip():
                print(f"Output: {result.stdout.strip()}")
            return True
        else:
            print(f"FAILED: {script_path} returned code {result.returncode}")
            if result.stderr.strip():
                print(f"Error: {result.stderr.strip()}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"TIMEOUT: {script_path} took too long")
        return False
    except Exception as e:
        print(f"ERROR running {script_path}: {e}")
        return False

def wait_for_laptop_specifications(max_wait=30):
    """Wait for laptop_specifications.json to be created"""
    print("Waiting for laptop specifications research to complete...")
    waited = 0
    while not os.path.exists("laptop_specifications.json") and waited < max_wait:
        print(f"Waiting for specifications... {waited}s/{max_wait}s", end='\r')
        time.sleep(1)
        waited += 1
    
    if os.path.exists("laptop_specifications.json"):
        print(f"Laptop specifications found after {waited}s")
        return True
    else:
        print(f"Laptop specifications timeout after {max_wait}s")
        return False

def run_scripts_concurrently():
    """Run gpt_tts.py and laptop_researcher.py concurrently"""
    print("STARTING SCRIPTS CONCURRENTLY")
    
    scripts_to_run = ["gpt_tts.py", "laptop_researcher.py"]
    
    # Use ThreadPoolExecutor to run scripts concurrently
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        # Submit both scripts for execution
        future_to_script = {
            executor.submit(run_script_with_timeout, script): script 
            for script in scripts_to_run
        }
        
        # Wait for all to complete and collect results
        results = {}
        for future in concurrent.futures.as_completed(future_to_script):
            script = future_to_script[future]
            try:
                results[script] = future.result()
            except Exception as exc:
                print(f'{script} generated an exception: {exc}')
                results[script] = False
    
    # Print summary
    print("EXECUTION SUMMARY")
    for script, success in results.items():
        status = "SUCCESS" if success else "FAILED"
        print(f"{script}: {status}")
    
    # Wait for laptop specifications to be generated if laptop_researcher was successful
    if results.get("laptop_researcher.py", False):
        wait_for_laptop_specifications(max_wait=45)
    
    return all(results.values())

def main():
    print("Laptop Model Detection Started...")
    
    try:
        print("Collecting system information...")
        system_info = get_laptop_model_from_apis()

        print("Collecting minimal browser information...")
        hardware_info = get_browser_hardware_info()

        print("Extracting System Info evidence...")
        model_detection = identify_laptop_model(hardware_info, system_info)

        print("DETECTION EVIDENCE (System Info)")
        for source, model in model_detection['evidence']:
            if source == "System Info":
                print(f"Source: {source}: {model}")

        # Save full JSON
        with open('system_info_evidence.json', 'w', encoding='utf-8') as f:
            json.dump({"system_info": system_info, "hardware_info": hardware_info}, f, indent=2, ensure_ascii=False)

        print("Evidence saved to 'system_info_evidence.json'")
        
        # Wait for JSON file to be created
        time.sleep(2)
        
        # Run scripts concurrently instead of sequentially
        success = run_scripts_concurrently()
        
        if success:
            print("All scripts completed successfully!")
        else:
            print("Some scripts had issues, but process completed")
        
        # Final check for required files (using ASCII characters only)
        print("FINAL FILE CHECK")
        required_files = ["system_info_evidence.json", "laptop_specifications.json"]
        for file in required_files:
            if os.path.exists(file):
                print(f"[OK] {file} - EXISTS")
            else:
                print(f"[MISSING] {file} - NOT FOUND")
        
        print("System information detection completed!")
        return True
        
    except Exception as e:
        print(f"Error in main: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)