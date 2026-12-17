
from ultralytics import YOLO


class VehicleDetector:

    VEHICLE_CLASSES = {
        2: "Car",
        3: "Motorcycle",
        5: "Bus",
        7: "Truck"
    }

    def __init__(self):
        print("Loading YOLO vehicle detection model...")

        self.model = YOLO("yolov8n.pt")

        print("Vehicle detection model loaded!")

    def detect(self, image, track=False):

        if track:
            results = self.model.track(
                source=image,
                conf=0.35,
                imgsz=640,
                device="cpu",
                persist=True,
                tracker="bytetrack.yaml",
                verbose=False
            )
        else:
            results = self.model.predict(
                source=image,
                conf=0.35,
                imgsz=640,
                device="cpu",
                verbose=False
            )

        result = results[0]
        detections = []

        for box in result.boxes:

            class_id = int(box.cls[0])

            if class_id not in self.VEHICLE_CLASSES:
                continue

            confidence = float(box.conf[0])

            x1, y1, x2, y2 = map(
                int,
                box.xyxy[0].tolist()
            )

            # Tracking ID is available during video tracking.
            tracking_id = None

            if box.id is not None:
                tracking_id = int(box.id[0])

            detections.append({
                "vehicle_type": self.VEHICLE_CLASSES[class_id],
                "confidence": round(confidence, 4),
                "tracking_id": tracking_id,
                "bounding_box": {
                    "x1": x1,
                    "y1": y1,
                    "x2": x2,
                    "y2": y2
                }
            })

        return {
            "detections": detections,
            "total_vehicles": len(detections),
            "annotated_image": result.plot()
        }


vehicle_detector = VehicleDetector()
