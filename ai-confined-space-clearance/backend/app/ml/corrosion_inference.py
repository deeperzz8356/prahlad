from ultralytics import YOLO
import cv2
import os

BASE_DIR = os.path.dirname(__file__)
MODEL_PATH = os.path.join(BASE_DIR, "corrosion_best.pt")

# LOAD MODEL ONCE
model = YOLO(MODEL_PATH)

def corrosion_percentage(result, img_path):
    img = cv2.imread(img_path)
    h, w, _ = img.shape
    img_area = h * w

    corrosion_area = 0
    if result.boxes is not None:
        for box in result.boxes.xyxy:
            x1, y1, x2, y2 = map(int, box)
            corrosion_area += (x2 - x1) * (y2 - y1)

    return (corrosion_area / img_area) * 100


def severity(pct):
    if pct < 5:
        return "Low"
    elif pct < 15:
        return "Medium"
    else:
        return "High"


def run_corrosion_inference(image_path: str):
    results = model.predict(
        source=image_path,
        conf=0.3,
        save=False
    )

    pct = float(corrosion_percentage(results[0], image_path))

    return {
        "corrosion_percent": round(pct, 2),
        "severity": severity(pct)
    }
