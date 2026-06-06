import cv2
import mediapipe as mp

def run_camera(mode="attendance", save_path=None):

    mp_face_detection = mp.solutions.face_detection
    mp_drawing = mp.solutions.drawing_utils

    face_detection = mp_face_detection.FaceDetection(
        model_selection=0,
        min_detection_confidence=0.5
    )

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        return "❌ Cannot open camera"

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_detection.process(rgb_frame)

        if results.detections:
            for detection in results.detections:
                mp_drawing.draw_detection(frame, detection)

        if mode == "register":
            cv2.putText(frame, "Press SPACE to Capture | ESC to Exit",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                        0.7, (0, 255, 0), 2)

        cv2.imshow("Face Detection", frame)

        key = cv2.waitKey(1)

        # SPACE key = capture
        if mode == "register" and key == 32:
            if save_path:
                cv2.imwrite(save_path, frame)
                cap.release()
                cv2.destroyAllWindows()
                return "✅ Face image captured successfully"

        # ESC key = exit
        if key == 27:
            break

    cap.release()
    cv2.destroyAllWindows()
    return "Camera closed"