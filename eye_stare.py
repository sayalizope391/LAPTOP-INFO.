import cv2
import time
import subprocess
import sys
import os

class StareDetector:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        self.stare_start_time = None
        self.stare_threshold = 3  # seconds to confirm stare
        self.is_detected = False

    def detect_stare(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)

        if len(faces) > 0:
            (x, y, w, h) = faces[0]

            # Check if the face is roughly centered in the frame
            frame_center_x = frame.shape[1] // 2
            face_center_x = x + w // 2
            center_diff = abs(face_center_x - frame_center_x)

            # If face is near the center → consider user looking at camera
            if center_diff < w * 0.25:  # within 25% margin
                if self.stare_start_time is None:
                    self.stare_start_time = time.time()
                    print("Face detected and centered - starting timer...")
                else:
                    duration = time.time() - self.stare_start_time
                    print(f"Staring... {duration:.1f}s", end='\r')
                    if duration >= self.stare_threshold and not self.is_detected:
                        self.is_detected = True
                        return True
            else:
                if self.stare_start_time is not None:
                    print("Face not centered - resetting timer")
                    self.stare_start_time = None
        else:
            if self.stare_start_time is not None:
                print("No face detected - resetting timer")
                self.stare_start_time = None

        return False

def run_system_info():
    """Run system_info.py automatically with detailed error handling"""
    print("Launching system information detection...")
    
    # Get the directory of the current script
    current_dir = os.path.dirname(os.path.abspath(__file__))
    system_info_path = os.path.join(current_dir, "system_info.py")
    
    # Check if system_info.py exists
    if not os.path.exists(system_info_path):
        print(f"Error: system_info.py not found at {system_info_path}")
        return False
    
    print(f"Found system_info.py at: {system_info_path}")
    
    try:
        # Run system_info.py using the same Python interpreter with full output
        print("Executing system_info.py...")
        result = subprocess.run(
            [sys.executable, system_info_path], 
            capture_output=True, 
            text=True,
            encoding='utf-8',
            errors='ignore',
            timeout=180,  # Increased timeout for concurrent execution
            cwd=current_dir
        )
        
        print("=" * 50)
        print("SYSTEM_INFO.PY COMPLETED")
        print("=" * 50)
        print(f"Return code: {result.returncode}")
        
        if result.returncode == 0:
            print("system_info.py completed successfully!")
            return True
        else:
            print(f"system_info.py failed with return code: {result.returncode}")
            if result.stderr:
                print(f"Error: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("system_info.py timed out after 180 seconds")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

def main():
    # Initialize camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open camera")
        sys.exit(1)
    
    detector = StareDetector()

    print("Look straight at the camera for 3 seconds...")
    print("Press Ctrl+C to stop the detection")
    print("Waiting for face detection...")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Error: Could not read frame")
                break

            # Flip frame horizontally for mirror effect
            frame = cv2.flip(frame, 1)

            # Detect stare without showing any window
            if detector.detect_stare(frame):
                print("\nSTARE DETECTED! Launching system information detection...")
                break

            # Small delay to prevent high CPU usage
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nDetection stopped by user")
        cap.release()
        sys.exit(0)

    finally:
        # Release camera
        cap.release()
        print("Camera released")

    if detector.is_detected:
        print("Proceeding to system information detection...")
        # Run system_info.py automatically
        success = run_system_info()
        if success:
            print("Pipeline completed successfully!")
            sys.exit(0)
        else:
            print("Pipeline failed!")
            sys.exit(1)
    else:
        print("Stare detection was not completed")
        sys.exit(1)

if __name__ == "__main__":
    main()