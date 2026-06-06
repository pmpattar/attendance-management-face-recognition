import cv2
import os
import numpy as np
import face_recognition
from database import mark_entry_exit, get_all_users, mark_subject_attendance, send_free_whatsapp

def extract_landmarks(frame):
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    face_locations = face_recognition.face_locations(rgb_frame)
    if face_locations:
        encodings = face_recognition.face_encodings(rgb_frame, face_locations)
        if encodings:
            return encodings[0]
    return None

def get_user_landmark(folder_path):
    if not os.path.exists(folder_path):
        return None
    for img_name in os.listdir(folder_path):
        img_path = os.path.join(folder_path, img_name)
        image = cv2.imread(img_path)
        if image is None:
            continue
        landmarks = extract_landmarks(image)
        if landmarks is not None:
            return landmarks
    return None

def check_face_exists(new_landmarks, threshold=0.5):
    users = get_all_users()
    for user_id, role, stored_landmarks in users:
        distance = np.linalg.norm(new_landmarks - stored_landmarks)
        if distance < threshold: 
            return user_id  
    return None 

def recognize_and_mark(attendance_type="Daily", subject=None):
    valid_users = get_all_users()

    if not valid_users:
        return "No registered users found in the database."

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return "Camera not accessible"

    marked_this_session = set()
    session_messages = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame)
        live_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

        for (top, right, bottom, left), live_landmarks in zip(face_locations, live_encodings):
            best_match_id = None
            best_match_role = None  
            best_distance = float('inf')

            for user_id, user_role, stored_landmarks in valid_users:
                distance = np.linalg.norm(live_landmarks - stored_landmarks)
                
                if distance < 0.5 and distance < best_distance:
                    best_distance = distance
                    best_match_id = user_id
                    best_match_role = user_role  

            if best_match_id:
                recognized_id = best_match_id
                
                if recognized_id not in marked_this_session:
                    if attendance_type == "Subject" and subject:
                        msg = mark_subject_attendance(recognized_id, best_match_role, subject)
                        send_free_whatsapp(recognized_id, f"Attendance for {subject}")
                    else:
                        msg = mark_entry_exit(recognized_id, best_match_role)
                        if "Entry" in msg:
                            send_free_whatsapp(recognized_id, "Campus Entry")
                        else:
                            send_free_whatsapp(recognized_id, "Campus Exit")
                    
                    session_messages.append(msg)
                    marked_this_session.add(recognized_id)

                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                cv2.putText(frame, f"{best_match_role}: {recognized_id}", (left, top - 10), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            else:
                cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
                cv2.putText(frame, "Unknown", (left, top - 10), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        if not face_locations:
            cv2.putText(frame, "Scanning area...", (30, 50), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)

        cv2.putText(frame, "Press ESC to close camera", (30, frame.shape[0] - 20), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        window_title = f"Class Scanner: {subject}" if attendance_type == "Subject" else "Unified Daily Scanner"
        cv2.imshow(window_title, frame)

        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()

    if session_messages:
        return " | ".join(session_messages)
    return "Camera closed. No new attendance recorded."