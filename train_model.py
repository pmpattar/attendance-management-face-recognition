import os
import cv2
import numpy as np
import pickle
import mediapipe as mp

from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split

from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.optimizers import Adam

DATASET_PATH = "dataset"
MODEL_PATH = "face_model.keras"
LABEL_PATH = "labels.pkl"

IMG_SIZE = 224

mp_face_detection = mp.solutions.face_detection
face_detector = mp_face_detection.FaceDetection(
    model_selection=0,
    min_detection_confidence=0.5
)

def extract_face(image):
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    results = face_detector.process(rgb)

    if results.detections:
        detection = results.detections[0]
        bbox = detection.location_data.relative_bounding_box

        h, w, _ = image.shape
        x1 = int(bbox.xmin * w)
        y1 = int(bbox.ymin * h)
        x2 = int((bbox.xmin + bbox.width) * w)
        y2 = int((bbox.ymin + bbox.height) * h)

        face = image[y1:y2, x1:x2]
        return face

    return None


def load_dataset():
    images = []
    labels = []

    for person in os.listdir(DATASET_PATH):
        person_path = os.path.join(DATASET_PATH, person)

        if not os.path.isdir(person_path):
            continue

        for img_name in os.listdir(person_path):
            img_path = os.path.join(person_path, img_name)

            img = cv2.imread(img_path)
            if img is None:
                continue

            face = extract_face(img)
            if face is None:
                continue

            face = cv2.resize(face, (IMG_SIZE, IMG_SIZE))
            face = preprocess_input(face)

            images.append(face)
            labels.append(person)

    return np.array(images), np.array(labels)


def train():
    print("Loading dataset...")
    X, y = load_dataset()

    print("Encoding labels...")
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)
    y_cat = to_categorical(y_encoded)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_cat, test_size=0.2, random_state=42
    )

    print("Building CNN model...")

    base_model = MobileNetV2(
        weights="imagenet",
        include_top=False,
        input_shape=(IMG_SIZE, IMG_SIZE, 3)
    )

    base_model.trainable = False

    x = base_model.output
    x = GlobalAveragePooling2D()(x)
    x = Dense(128, activation="relu")(x)
    output = Dense(len(le.classes_), activation="softmax")(x)

    model = Model(inputs=base_model.input, outputs=output)

    model.compile(
        optimizer=Adam(0.001),
        loss="categorical_crossentropy",
        metrics=["accuracy"]
    )

    print("Training model...")
    model.fit(X_train, y_train, epochs=10, validation_data=(X_test, y_test))

    print("Saving model...")
    model.save(MODEL_PATH)

    with open(LABEL_PATH, "wb") as f:
        pickle.dump(le, f)

    print("Training complete!")


if __name__ == "__main__":
    train()
