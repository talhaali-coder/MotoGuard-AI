
from pathlib import Path
from ultralytics import YOLO


class HelmetDetector:

    CLASSES = {
        0: "Rider",
        1: "Helmet",
        2: "Plate",
        3: "NoHelmet"
    }

    def __init__(self):
        model_path = (
            Path(__file__).resolve().parents[2]
            / "models"
            / "helmet_detector"
            / "HelmetDetection.onnx"
        )

        print("Loading motorcycle helmet detection model...")

        self.model = YOLO(str(model_path), task="detect")

        print("Helmet detection model loaded!")

    def detect(self, image):
        results = self.model.predict(
            source=image,
            imgsz=768,
            conf=0.35,
            iou=0.45,
            device="cpu",
            verbose=False
        )

        result = results[0]
        detections = []

        for box in result.boxes:
            class_id = int(box.cls[0])

            if class_id not in self.CLASSES:
                continue

            confidence = float(box.conf[0])
            x1, y1, x2, y2 = map(
                int, box.xyxy[0].tolist()
            )

            detections.append({
                "class_id": class_id,
                "class_name": self.CLASSES[class_id],
                "confidence": round(confidence, 4),
                "bounding_box": {
                    "x1": x1,
                    "y1": y1,
                    "x2": x2,
                    "y2": y2
                },
                "potential_violation": class_id == 3
            })

        return {
            "detections": detections,
            "annotated_image": result.plot()
        }


helmet_detector = HelmetDetector()
