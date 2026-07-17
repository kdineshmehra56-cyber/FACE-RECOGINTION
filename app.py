from flask import Flask, render_template, request, jsonify, Response, send_from_directory
import os
import cv2
import face_recognition
import numpy as np
import pandas as pd
from datetime import datetime

# Initialize Flask App
app = Flask(__name__, template_folder='.', static_folder='.', static_url_path='')

DATASET_PATH = "dataset"
ATTENDANCE_FILE = "Attendance_{date}.xlsx"
os.makedirs(DATASET_PATH, exist_ok=True)

# Global variables for camera stream
camera = None
mode = None  # 'register', 'attendance', None
register_name = ""

known_faces = []
known_names = []

def load_known_faces():
    global known_faces, known_names
    known_faces = []
    known_names = []
    print("Loading encodings...")
    if not os.path.exists(DATASET_PATH):
        return
    for filename in os.listdir(DATASET_PATH):
        if filename.endswith((".jpg", ".png")):
            filepath = os.path.join(DATASET_PATH, filename)
            img = face_recognition.load_image_file(filepath)
            encodings = face_recognition.face_encodings(img)
            if len(encodings) > 0:
                known_faces.append(encodings[0])
                known_names.append(os.path.splitext(filename)[0].upper())
    print(f"Loaded {len(known_names)} known faces.")

load_known_faces()

def write_to_excel(name):
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")
    excel_filename = ATTENDANCE_FILE.format(date=date_str)
    
    if not os.path.exists(excel_filename):
        df = pd.DataFrame(columns=["Name", "Date", "Time"])
    else:
        try:
            df = pd.read_excel(excel_filename)
        except Exception:
            df = pd.DataFrame(columns=["Name", "Date", "Time"])
            
    if name in df["Name"].values:
        return False
        
    new_row = pd.DataFrame({"Name": [name], "Date": [date_str], "Time": [time_str]})
    df = pd.concat([df, new_row], ignore_index=True)
    df.to_excel(excel_filename, index=False)
    return True

def generate_frames():
    global camera, mode, register_name
    if camera is None or not camera.isOpened():
        camera = cv2.VideoCapture(0)
    
    while True:
        if camera is None:
            break
        success, frame = camera.read()
        if not success:
            break
        else:
            if mode == 'attendance':
                small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
                rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
                face_locations = face_recognition.face_locations(rgb_small_frame)
                face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
                
                for face_encoding, face_location in zip(face_encodings, face_locations):
                    matches = face_recognition.compare_faces(known_faces, face_encoding, tolerance=0.5)
                    name = "UNKNOWN"
                    face_distances = face_recognition.face_distance(known_faces, face_encoding)
                    if len(face_distances) > 0:
                        best_match_index = np.argmin(face_distances)
                        if matches[best_match_index]:
                            name = known_names[best_match_index]
                            write_to_excel(name)

                    top, right, bottom, left = face_location
                    top *= 4
                    right *= 4
                    bottom *= 4
                    left *= 4
                    
                    color = (0, 255, 0) if name != "UNKNOWN" else (0, 0, 255)
                    cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                    cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
                    cv2.putText(frame, name, (left + 6, bottom - 6), cv2.FONT_HERSHEY_DUPLEX, 1.0, (255, 255, 255), 1)

            ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/style.css')
def css():
    return send_from_directory('.', 'style.css')

@app.route('/script.js')
def js():
    return send_from_directory('.', 'script.js')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/stats', methods=['GET'])
def get_stats():
    total_registered = len([f for f in os.listdir(DATASET_PATH) if f.endswith(('.jpg', '.png'))]) if os.path.exists(DATASET_PATH) else 0
    
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    excel_filename = ATTENDANCE_FILE.format(date=date_str)
    
    present_today = 0
    logs = []
    
    if os.path.exists(excel_filename):
        try:
            df = pd.read_excel(excel_filename)
            present_today = len(df)
            for _, row in df.iloc[::-1].head(10).iterrows():
                # Extract initials
                name_parts = str(row['Name']).split()
                initials = (name_parts[0][0] if name_parts else "") + (name_parts[1][0] if len(name_parts) > 1 else "")
                if not initials: initials = "U"
                
                logs.append({
                    "name": row['Name'],
                    "initials": initials.upper(),
                    "date": row['Date'],
                    "time": row['Time'],
                    "status": "Present"
                })
        except:
            pass
            
    absent_today = total_registered - present_today
    if absent_today < 0: absent_today = 0

    return jsonify({
        "total": total_registered,
        "present": present_today,
        "absent": absent_today,
        "logs": logs
    })

@app.route('/api/register/start', methods=['POST'])
def start_register():
    global mode, register_name
    data = request.json
    name = data.get('name', '').strip()
    if not name:
        return jsonify({"error": "Name is required"}), 400
    
    register_name = name
    mode = 'register'
    return jsonify({"success": True})

@app.route('/api/register/capture', methods=['POST'])
def capture_register():
    global camera, register_name, mode
    if not register_name or camera is None:
        return jsonify({"error": "Camera not active or name not set"}), 400
        
    ret, frame = camera.read()
    if ret:
        filepath = os.path.join(DATASET_PATH, f"{register_name}.jpg")
        cv2.imwrite(filepath, frame)
        load_known_faces()
        mode = None
        if camera:
            camera.release()
            camera = None
        return jsonify({"success": True, "message": f"Face for {register_name} registered successfully!"})
    
    return jsonify({"error": "Failed to capture frame"}), 500

@app.route('/api/attendance/start', methods=['POST'])
def start_attendance():
    global mode
    load_known_faces()
    if len(known_faces) == 0:
        return jsonify({"error": "No registered faces found. Please register first."}), 400
        
    mode = 'attendance'
    return jsonify({"success": True})

@app.route('/api/attendance/stop', methods=['POST'])
def stop_attendance():
    global mode, camera
    mode = None
    if camera is not None:
        camera.release()
        camera = None
    return jsonify({"success": True})

from flask import send_file

@app.route('/api/export', methods=['GET'])
def export_data():
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    excel_filename = ATTENDANCE_FILE.format(date=date_str)
    
    if os.path.exists(excel_filename):
        return send_file(excel_filename, as_attachment=True)
    else:
        return jsonify({"error": "No attendance data for today yet."}), 404

if __name__ == '__main__':
    app.run(debug=True, threaded=True)
