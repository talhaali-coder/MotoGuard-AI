
from pathlib import Path
import uuid
import re

import cv2
import easyocr
from ultralytics import YOLO


class PlateDetector:

    def __init__(self):
        self.base_dir = Path(__file__).resolve().parents[2]

        model_path = (
            self.base_dir
            / "models"
            / "plate_detector"
            / "plate_best.pt"
        )

        self.evidence_dir = (
            self.base_dir / "evidence" / "number_plates"
        )
        self.evidence_dir.mkdir(parents=True, exist_ok=True)

        print("Loading number plate detection model...")
        self.model = YOLO(str(model_path))
        print("Number plate detection model loaded!")

        print("Loading EasyOCR...")
        self.reader = easyocr.Reader(["en"], gpu=False)
        print("EasyOCR loaded successfully!")

    def read_plate(self, plate_crop):
        if plate_crop is None or plate_crop.size == 0:
            return "", 0.0

        height, width = plate_crop.shape[:2]

        if width < 10 or height < 10:
            return "", 0.0

        # Enlarge small number plates for OCR.
        enlarged = cv2.resize(
            plate_crop,
            None,
            fx=2,
            fy=2,
            interpolation=cv2.INTER_CUBIC
        )

        gray = cv2.cvtColor(enlarged, cv2.COLOR_BGR2GRAY)

        # Improve contrast.
        gray = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        ).apply(gray)

        results = self.reader.readtext(
            gray,
            detail=1,
            paragraph=False,
            allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        )

        if not results:
            return "", 0.0

        texts = []
        confidences = []

        for _, text, confidence in results:
            cleaned = re.sub(r"[^A-Za-z0-9]", "", text).upper()

            if cleaned:
                texts.append(cleaned)
                confidences.append(float(confidence))

        if not texts:
            return "", 0.0

        plate_text = " ".join(texts)
        average_confidence = sum(confidences) / len(confidences)

        return plate_text, round(average_confidence, 4)

    def detect(self, image, save_crops=False):
        results = self.model.predict(
            source=image,
            conf=0.35,
            imgsz=640,
            device="cpu",
            verbose=False
        )

        result = results[0]
        annotated_image = image.copy()
        detections = []

        for box in result.boxes:

            confidence = float(box.conf[0])

            x1, y1, x2, y2 = map(
                int,
                box.xyxy[0].tolist()
            )

            height, width = image.shape[:2]

            x1 = max(0, min(x1, width - 1))
            y1 = max(0, min(y1, height - 1))
            x2 = max(0, min(x2, width))
            y2 = max(0, min(y2, height))

            if x2 <= x1 or y2 <= y1:
                continue

            plate_crop = image[y1:y2, x1:x2]

            plate_text, ocr_confidence = self.read_plate(
                plate_crop
            )

            crop_path = None

            if save_crops:
                filename = f"{uuid.uuid4().hex}.jpg"
                full_path = self.evidence_dir / filename

                if cv2.imwrite(str(full_path), plate_crop):
                    crop_path = f"number_plates/{filename}"

            label = (
                f"{plate_text} ({confidence:.2f})"
                if plate_text
                else f"Plate ({confidence:.2f})"
            )

            cv2.rectangle(
                annotated_image,
                (x1, y1),
                (x2, y2),
                (255, 180, 0),
                2
            )

            cv2.putText(
                annotated_image,
                label,
                (x1, max(20, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 180, 0),
                2
            )

            detections.append({
                "plate_text": plate_text,
                "detection_confidence": round(confidence, 4),
                "ocr_confidence": ocr_confidence,
                "bounding_box": {
                    "x1": x1,
                    "y1": y1,
                    "x2": x2,
                    "y2": y2
                },
                "crop_path": crop_path
            })

        return {
            "detections": detections,
            "total_plates": len(detections),
            "annotated_image": annotated_image
        }


plate_detector = PlateDetector()
