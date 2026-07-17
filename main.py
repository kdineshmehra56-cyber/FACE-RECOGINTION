import cv2
import face_recognition
import os
import numpy as np
from datetime import datetime
import pandas as pd
import tkinter as tk
from tkinter import messagebox, simpledialog

# Settings
DATASET_PATH = "dataset"
ATTENDANCE_FILE = "Attendance_{date}.xlsx"

# Ensure dataset directory exists
os.makedirs(DATASET_PATH, exist_ok=True)

class FaceAttendanceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Face Recognition Attendance System")
        self.root.geometry("400x300")
        self.root.configure(bg="#2E3440")
        
        # Title Label
        title_label = tk.Label(root, text="Attendance System", font=("Helvetica", 20, "bold"), bg="#2E3440", fg="white")
        title_label.pack(pady=30)
        
        # Buttons
        btn_register = tk.Button(root, text="Register New Face", command=self.register_face, font=("Helvetica", 14), bg="#81A1C1", fg="black", width=20)
        btn_register.pack(pady=10)
        
        btn_attend = tk.Button(root, text="Take Attendance", command=self.mark_attendance, font=("Helvetica", 14), bg="#A3BE8C", fg="black", width=20)
        btn_attend.pack(pady=10)
        
        self.known_faces = []
        self.known_names = []

    def get_known_faces(self):
        """Loads valid face encodings from the dataset directory."""
        self.known_faces = []
        self.known_names = []
        print("Loading encodings...")
        # Get all image files from dataset
        for filename in os.listdir(DATASET_PATH):
            if filename.endswith(".jpg") or filename.endswith(".png"):
                filepath = os.path.join(DATASET_PATH, filename)
                img = face_recognition.load_image_file(filepath)
                encodings = face_recognition.face_encodings(img)
                if len(encodings) > 0:
                    self.known_faces.append(encodings[0])
                    # Remove file extension for the name
                    self.known_names.append(os.path.splitext(filename)[0].upper())
        print(f"Loaded {len(self.known_names)} known faces.")

    def register_face(self):
        name = simpledialog.askstring("Input", "Enter Your Name:", parent=self.root)
        if not name:
            return
        
        # Open Camera
        cap = cv2.VideoCapture(0)
        messagebox.showinfo("Instructions", "Look at the camera and press 's' to capture your face and save.")
        
        saved = False
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Show live feed
            cv2.imshow('Registration', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('s'):
                # Save the image
                filepath = os.path.join(DATASET_PATH, f"{name}.jpg")
                cv2.imwrite(filepath, frame)
                saved = True
                break
            elif key == ord('q'):
                break
                
        cap.release()
        cv2.destroyAllWindows()
        
        if saved:
            messagebox.showinfo("Success", f"Face for {name} registered successfully!")
            
    def write_to_excel(self, name):
        """Writes the recognized name to an Excel file with Date and Time."""
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")
        
        excel_filename = ATTENDANCE_FILE.format(date=date_str)
        
        # Check if file exists, if not create empty DataFrame
        if not os.path.exists(excel_filename):
            df = pd.DataFrame(columns=["Name", "Date", "Time"])
        else:
            try:
                df = pd.read_excel(excel_filename)
            except Exception as e:
                print("Could not read excel file. Creating new.", e)
                df = pd.DataFrame(columns=["Name", "Date", "Time"])
                
        # Check if already marked today
        if name in df["Name"].values:
            # Person already marked for today
            return False
            
        # Append new row using pd.concat for modern pandas compatibility
        new_row = pd.DataFrame({"Name": [name], "Date": [date_str], "Time": [time_str]})
        df = pd.concat([df, new_row], ignore_index=True)
        
        # Save to Excel
        df.to_excel(excel_filename, index=False)
        return True

    def mark_attendance(self):
        self.get_known_faces()
        
        if len(self.known_faces) == 0:
            messagebox.showerror("Error", "No registered faces found. Please register first.")
            return
            
        messagebox.showinfo("Instructions", "Opening WebCam. Looking for faces. Press 'q' to stop.")
        
        cap = cv2.VideoCapture(0)
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            # Resize frame for faster processing
            small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            
            # Convert BGR to RGB (which face_recognition requires)
            rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            
            # Find all face locations and encodings in current frame
            face_locations = face_recognition.face_locations(rgb_small_frame)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
            
            for face_encoding, face_location in zip(face_encodings, face_locations):
                matches = face_recognition.compare_faces(self.known_faces, face_encoding, tolerance=0.5)
                name = "UNKNOWN"
                
                # Or use face distance to get the best match
                face_distances = face_recognition.face_distance(self.known_faces, face_encoding)
                if len(face_distances) > 0:
                    best_match_index = np.argmin(face_distances)
                    if matches[best_match_index]:
                        name = self.known_names[best_match_index]
                        
                        # Mark Attendance
                        marked = self.write_to_excel(name)
                        if marked:
                            print(f"Attendance marked for {name}!")

                # Scale back up face locations since we used 0.25 resize
                top, right, bottom, left = face_location
                top *= 4
                right *= 4
                bottom *= 4
                left *= 4
                
                # Draw a box around the face
                color = (0, 255, 0) if name != "UNKNOWN" else (0, 0, 255)
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                
                # Draw a label with a name below the face
                cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
                cv2.putText(frame, name, (left + 6, bottom - 6), cv2.FONT_HERSHEY_DUPLEX, 1.0, (255, 255, 255), 1)

            cv2.imshow('Attendance Scanner', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    root = tk.Tk()
    app = FaceAttendanceApp(root)
    root.mainloop()
