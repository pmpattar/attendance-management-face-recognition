import os
import cv2

def capture_images(student_id):

    folder_path = os.path.join("dataset", student_id)
    os.makedirs(folder_path, exist_ok=True)

    cap = cv2.VideoCapture(0)

    count = 0

    while count < 1:
        ret, frame = cap.read()
        if not ret:
            break

        cv2.imshow("Capturing Faces - Press ESC to stop", frame)

        file_path = os.path.join(folder_path, f"img_{count}.jpg")
        cv2.imwrite(file_path, frame)

        count += 1

        if cv2.waitKey(200) & 0xFF == 27:  # ESC key
            break

    cap.release()
    cv2.destroyAllWindows()

    return f"{count} images captured for {student_id}"