
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
from datetime import datetime, timezone

import cv2
import numpy as np
import uuid
import subprocess
import json

from app.detection.plate_detector import plate_detector
from app.detection.vehicle_detector import vehicle_detector
from app.detection.helmet_detector import helmet_detector


router = APIRouter()

BASE_DIR = Path(__file__).resolve().parents[2]

UPLOAD_DIR = BASE_DIR / "uploads"
RESULT_DIR = BASE_DIR / "results"
EVIDENCE_DIR = RESULT_DIR / "evidence"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
RESULT_DIR.mkdir(parents=True, exist_ok=True)
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

MAX_SIZE = 100 * 1024 * 1024


# =========================================================
# ANNOTATION FUNCTIONS
# =========================================================

def draw_plate_detections(image, detections):

    output = image.copy()

    for item in detections:

        box = item["bounding_box"]

        x1, y1 = box["x1"], box["y1"]
        x2, y2 = box["x2"], box["y2"]

        plate_text = item["plate_text"]
        confidence = item["detection_confidence"]

        label = (
            f"{plate_text} ({confidence:.2f})"
            if plate_text
            else f"Number Plate ({confidence:.2f})"
        )

        color = (255, 180, 0)

        cv2.rectangle(
            output,
            (x1, y1),
            (x2, y2),
            color,
            2
        )

        cv2.putText(
            output,
            label,
            (x1, max(20, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2
        )

    return output


def draw_helmet_detections(image, detections):

    output = image.copy()

    for item in detections:

        box = item["bounding_box"]

        x1, y1 = box["x1"], box["y1"]
        x2, y2 = box["x2"], box["y2"]

        is_violation = item["potential_violation"]

        color = (
            (0, 0, 255)
            if is_violation
            else (0, 200, 0)
        )

        label = (
            f'{item["class_name"]} '
            f'{item["confidence"]:.2f}'
        )

        cv2.rectangle(
            output,
            (x1, y1),
            (x2, y2),
            color,
            2
        )

        cv2.putText(
            output,
            label,
            (x1, max(20, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2
        )

    return output


# =========================================================
# BOUNDING BOX HELPERS
# =========================================================

def get_box_center(box):

    return (
        (box["x1"] + box["x2"]) / 2,
        (box["y1"] + box["y2"]) / 2
    )


def point_inside_box(point, box):

    x, y = point

    return (
        box["x1"] <= x <= box["x2"]
        and box["y1"] <= y <= box["y2"]
    )


def expand_box(
    box,
    image_width,
    image_height,
    x_ratio=0.25,
    top_ratio=0.50,
    bottom_ratio=0.20
):

    box_width = box["x2"] - box["x1"]
    box_height = box["y2"] - box["y1"]

    return {
        "x1": max(
            0,
            int(box["x1"] - box_width * x_ratio)
        ),
        "y1": max(
            0,
            int(box["y1"] - box_height * top_ratio)
        ),
        "x2": min(
            image_width,
            int(box["x2"] + box_width * x_ratio)
        ),
        "y2": min(
            image_height,
            int(box["y2"] + box_height * bottom_ratio)
        )
    }


def box_intersection_ratio(box_a, box_b):

    x1 = max(box_a["x1"], box_b["x1"])
    y1 = max(box_a["y1"], box_b["y1"])

    x2 = min(box_a["x2"], box_b["x2"])
    y2 = min(box_a["y2"], box_b["y2"])

    if x2 <= x1 or y2 <= y1:
        return 0.0

    intersection = (x2 - x1) * (y2 - y1)

    area_a = max(
        1,
        (box_a["x2"] - box_a["x1"])
        * (box_a["y2"] - box_a["y1"])
    )

    return intersection / area_a


def crop_detection(image, detection):

    if detection is None:
        return None

    box = detection["bounding_box"]

    height, width = image.shape[:2]

    x1 = max(0, min(box["x1"], width - 1))
    y1 = max(0, min(box["y1"], height - 1))

    x2 = max(0, min(box["x2"], width))
    y2 = max(0, min(box["y2"], height))

    if x2 <= x1 or y2 <= y1:
        return None

    return image[y1:y2, x1:x2].copy()


def save_evidence_crop(image, detection, path):

    if detection is None:
        return None

    crop = crop_detection(image, detection)

    if crop is None or crop.size == 0:
        return None

    if cv2.imwrite(str(path), crop):

        return str(
            path.relative_to(RESULT_DIR)
        ).replace("\\", "/")

    return None


# =========================================================
# AUTOMATIC NO-HELMET EVIDENCE CAPTURE
# =========================================================

def capture_helmet_evidence(
    image,
    annotated_image,
    vehicle_detections,
    helmet_detections,
    plate_detections,
    video_event_state=None,
    frame_index=None,
    max_event_gap_frames=50,
    source_type="Image",
    video_timestamp_seconds=None
):

    height, width = image.shape[:2]

    evidence_records = []

    no_helmet_detections = [
        item for item in helmet_detections
        if item["class_name"] == "NoHelmet"
    ]

    riders = [
        item for item in helmet_detections
        if item["class_name"] == "Rider"
    ]

    motorcycles = [
        item for item in vehicle_detections
        if item["vehicle_type"] == "Motorcycle"
    ]

    for violation in no_helmet_detections:

        violation_box = violation["bounding_box"]

        violation_center = get_box_center(
            violation_box
        )
        
                # Avoid duplicate evidence for the same video event.
        if video_event_state is not None and frame_index is not None:

            center_x = violation_center[0] / max(width, 1)
            center_y = violation_center[1] / max(height, 1)

            matching_event = None

            for event in video_event_state:

                frame_gap = frame_index - event["last_frame"]

                distance = (
                    (center_x - event["center_x"]) ** 2
                    + (center_y - event["center_y"]) ** 2
                ) ** 0.5

                if frame_gap <= max_event_gap_frames and distance < 0.12:
                    matching_event = event
                    break

            if matching_event is not None:

                matching_event["center_x"] = center_x
                matching_event["center_y"] = center_y
                matching_event["last_frame"] = frame_index

                continue

            video_event_state.append({
                "center_x": center_x,
                "center_y": center_y,
                "last_frame": frame_index
            })

        # ---------------------------------------------
        # 1. Find matching rider
        # ---------------------------------------------

        matching_riders = [
            rider for rider in riders
            if point_inside_box(
                violation_center,
                rider["bounding_box"]
            )
        ]

        rider = (
            max(
                matching_riders,
                key=lambda item: item["confidence"]
            )
            if matching_riders
            else None
        )

        rider_crop_detection = rider or violation

        rider_box = rider_crop_detection["bounding_box"]

        rider_center = get_box_center(rider_box)

        # ---------------------------------------------
        # 2. Find matching motorcycle
        # ---------------------------------------------

        motorcycle_candidates = []

        for motorcycle in motorcycles:

            motorcycle_box = motorcycle["bounding_box"]

            expanded_motorcycle = expand_box(
                motorcycle_box,
                width,
                height
            )

            overlap = box_intersection_ratio(
                rider_box,
                expanded_motorcycle
            )

            center_matches = point_inside_box(
                rider_center,
                expanded_motorcycle
            )

            if overlap > 0.05 or center_matches:

                motor_center = get_box_center(
                    motorcycle_box
                )

                distance = (
                    (
                        rider_center[0] - motor_center[0]
                    ) / max(width, 1)
                ) ** 2 + (
                    (
                        rider_center[1] - motor_center[1]
                    ) / max(height, 1)
                ) ** 2

                motorcycle_candidates.append(
                    (distance, motorcycle)
                )

        motorcycle = (
            min(
                motorcycle_candidates,
                key=lambda item: item[0]
            )[1]
            if motorcycle_candidates
            else None
        )

        # ---------------------------------------------
        # 3. Find matching number plate
        # ---------------------------------------------

        matching_plates = []

        if motorcycle is not None:

            motorcycle_box = motorcycle["bounding_box"]

            expanded_motorcycle = expand_box(
                motorcycle_box,
                width,
                height,
                x_ratio=0.15,
                top_ratio=0.15,
                bottom_ratio=0.15
            )

            for plate in plate_detections:

                plate_center = get_box_center(
                    plate["bounding_box"]
                )

                if point_inside_box(
                    plate_center,
                    expanded_motorcycle
                ):

                    matching_plates.append(plate)

        plate = (
            max(
                matching_plates,
                key=lambda item: item["detection_confidence"]
            )
            if matching_plates
            else None
        )

        # ---------------------------------------------
        # 4. Create evidence folder
        # ---------------------------------------------

        evidence_id = uuid.uuid4().hex

        event_dir = EVIDENCE_DIR / evidence_id

        event_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        # ---------------------------------------------
        # 5. Create annotated evidence image
        # ---------------------------------------------

        evidence_image = annotated_image.copy()

        x1 = violation_box["x1"]
        y1 = violation_box["y1"]
        x2 = violation_box["x2"]
        y2 = violation_box["y2"]

        cv2.rectangle(
            evidence_image,
            (x1, y1),
            (x2, y2),
            (0, 0, 255),
            3
        )

        cv2.putText(
            evidence_image,
            "POTENTIAL NO-HELMET VIOLATION",
            (max(5, x1), max(25, y1 - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 0, 255),
            2
        )

        evidence_path = event_dir / "evidence.jpg"

        if not cv2.imwrite(
            str(evidence_path),
            evidence_image
        ):
            continue

        # ---------------------------------------------
        # 6. Save individual crops
        # ---------------------------------------------

        rider_path = save_evidence_crop(
            image,
            rider_crop_detection,
            event_dir / "rider.jpg"
        )

        vehicle_path = save_evidence_crop(
            image,
            motorcycle,
            event_dir / "motorcycle.jpg"
        )

        plate_path = save_evidence_crop(
            image,
            plate,
            event_dir / "number_plate.jpg"
        )

        # ---------------------------------------------
        # 7. Create evidence metadata
        # ---------------------------------------------

        timestamp = datetime.now(
            timezone.utc
        ).isoformat()

        fully_associated = (
            rider is not None
            and motorcycle is not None
            and plate is not None
        )

        record = {

            "evidence_id": evidence_id,

            "violation_type": "No Helmet",
            
            "source_type": source_type,
            
            "video_frame_number": frame_index,
            
            "video_timestamp_seconds": video_timestamp_seconds,

            "review_status": "Pending Review",

            "violation_confidence": (
                violation["confidence"]
            ),

            "rider_confidence": (
                rider["confidence"]
                if rider else None
            ),

            "timestamp": timestamp,

            "vehicle_type": (
                motorcycle["vehicle_type"]
                if motorcycle else None
            ),

            "vehicle_confidence": (
                motorcycle["confidence"]
                if motorcycle else None
            ),

            "number_plate": (
                plate["plate_text"]
                if plate else None
            ),

            "plate_detection_confidence": (
                plate["detection_confidence"]
                if plate else None
            ),

            "plate_ocr_confidence": (
                plate["ocr_confidence"]
                if plate else None
            ),

            "association_status": (
                "Vehicle and plate associated"
                if fully_associated
                else "Incomplete - manual review required"
            ),

            "evidence_image": (
                f"evidence/{evidence_id}/evidence.jpg"
            ),

            "rider_image": rider_path,

            "vehicle_image": vehicle_path,

            "plate_image": plate_path
        }

        metadata_path = event_dir / "record.json"

        metadata_path.write_text(
            json.dumps(record, indent=4),
            encoding="utf-8"
        )

        evidence_records.append(record)

    return evidence_records


# =========================================================
# FRAME ANALYSIS
# =========================================================

def analyze_frame(frame, save_plate_crops=False, track=False):

    vehicle_result = vehicle_detector.detect(
        frame,
        track=track
    )

    helmet_result = helmet_detector.detect(frame)

    plate_result = plate_detector.detect(
        frame,
        save_crops=save_plate_crops
    )

    annotated = vehicle_result[
        "annotated_image"
    ].copy()

    annotated = draw_helmet_detections(
        annotated,
        helmet_result["detections"]
    )

    annotated = draw_plate_detections(
        annotated,
        plate_result["detections"]
    )

    return (
        annotated,
        vehicle_result,
        helmet_result,
        plate_result
    )


# =========================================================
# STATUS
# =========================================================

@router.get("/status")
def analysis_status():

    return {
        "status": "ready",
        "modules": [
            "Vehicle Detection",
            "Motorcycle Helmet Detection",
            "Number Plate Detection",
            "Number Plate OCR",
            "Automatic Helmet Evidence Capture",
            "Image Analysis",
            "Video Analysis"
        ]
    }


# =========================================================
# VEHICLE IMAGE ROUTE
# =========================================================

@router.post("/vehicles/image")
async def detect_vehicles(file: UploadFile = File(...)):

    return await process_image(file)


# =========================================================
# IMAGE ANALYSIS
# =========================================================

@router.post("/analyze/image")
async def process_image(file: UploadFile = File(...)):

    extension = Path(
        file.filename or ""
    ).suffix.lower()

    if extension not in {".jpg", ".jpeg", ".png"}:

        raise HTTPException(
            400,
            "Upload JPG, JPEG or PNG images only."
        )

    contents = await file.read()

    if not contents:
        raise HTTPException(
            400,
            "Uploaded image is empty."
        )

    if len(contents) > 10 * 1024 * 1024:

        raise HTTPException(
            413,
            "Image must not exceed 10 MB."
        )

    image = cv2.imdecode(
        np.frombuffer(contents, np.uint8),
        cv2.IMREAD_COLOR
    )

    if image is None:

        raise HTTPException(
            400,
            "Invalid image file."
        )

    unique_id = uuid.uuid4().hex

    original_name = f"{unique_id}{extension}"

    result_name = f"{unique_id}_analysis.jpg"

    original_path = UPLOAD_DIR / original_name

    result_path = RESULT_DIR / result_name

    try:

        original_path.write_bytes(contents)

        (
            annotated,
            vehicle_result,
            helmet_result,
            plate_result
        ) = analyze_frame(
            image,
            save_plate_crops=True,
            track=False
        )

        # Automatically capture potential NoHelmet evidence.
        evidence_records = capture_helmet_evidence(
            image=image,
            annotated_image=annotated,
            vehicle_detections=vehicle_result["detections"],
            helmet_detections=helmet_result["detections"],
            plate_detections=plate_result["detections"]
        )

        if not cv2.imwrite(
            str(result_path),
            annotated
        ):

            raise RuntimeError(
                "Could not save annotated image."
            )

        vehicle_summary = {
            "Car": 0,
            "Motorcycle": 0,
            "Bus": 0,
            "Truck": 0
        }

        for item in vehicle_result["detections"]:

            vehicle_summary[
                item["vehicle_type"]
            ] += 1

        helmet_detections = helmet_result["detections"]

        # Add browser-accessible URLs.
        for record in evidence_records:

            record["evidence_image_url"] = (
                f'/results/{record["evidence_image"]}'
            )

            if record["rider_image"]:

                record["rider_image_url"] = (
                    f'/results/{record["rider_image"]}'
                )

            if record["vehicle_image"]:

                record["vehicle_image_url"] = (
                    f'/results/{record["vehicle_image"]}'
                )

            if record["plate_image"]:

                record["plate_image_url"] = (
                    f'/results/{record["plate_image"]}'
                )

        return {

            "status": "success",

            "message": "Image analysis completed.",

            "vehicle_summary": vehicle_summary,

            "total_vehicles": vehicle_result["total_vehicles"],

            "vehicle_detections": vehicle_result["detections"],

            "helmet_detections": helmet_detections,

            "plate_detections": plate_result["detections"],

            "total_plates": plate_result["total_plates"],

            "potential_helmet_violations": sum(
                item["potential_violation"]
                for item in helmet_detections
            ),

            "captured_helmet_evidence": len(
                evidence_records
            ),

            "helmet_violation_evidence": evidence_records,

            "original_image": original_name,

            "annotated_image_url": (
                f"/results/{result_name}"
            )
        }

    except Exception as e:

        result_path.unlink(missing_ok=True)

        raise HTTPException(
            500,
            f"Image analysis failed: {str(e)}"
        )


# =========================================================
# VIDEO ANALYSIS
# =========================================================

@router.post("/analyze/video")
async def process_video(file: UploadFile = File(...)):

    extension = Path(
        file.filename or ""
    ).suffix.lower()

    if extension not in {
        ".mp4",
        ".avi",
        ".mov",
        ".mkv"
    }:

        raise HTTPException(
            400,
            "Upload MP4, AVI, MOV or MKV videos only."
        )

    contents = await file.read()

    if not contents:

        raise HTTPException(
            400,
            "Uploaded video is empty."
        )

    if len(contents) > MAX_SIZE:

        raise HTTPException(
            413,
            "Video must not exceed 100 MB."
        )

    unique_id = uuid.uuid4().hex

    input_name = f"{unique_id}{extension}"

    temp_output_name = f"{unique_id}_temp.mp4"

    output_name = f"{unique_id}_analysis.mp4"

    input_path = UPLOAD_DIR / input_name

    temp_output_path = RESULT_DIR / temp_output_name

    output_path = RESULT_DIR / output_name

    input_path.write_bytes(contents)

    capture = cv2.VideoCapture(
        str(input_path)
    )

    if not capture.isOpened():

        input_path.unlink(missing_ok=True)

        raise HTTPException(
            400,
            "Could not open uploaded video."
        )

    fps = capture.get(cv2.CAP_PROP_FPS)

    if not fps or fps <= 0 or fps > 120:
        fps = 25.0

    width = int(
        capture.get(cv2.CAP_PROP_FRAME_WIDTH)
    )

    height = int(
        capture.get(cv2.CAP_PROP_FRAME_HEIGHT)
    )

    if width <= 0 or height <= 0:

        capture.release()

        input_path.unlink(missing_ok=True)

        raise HTTPException(
            400,
            "Invalid video dimensions."
        )

    writer = cv2.VideoWriter(
        str(temp_output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height)
    )

    if not writer.isOpened():

        capture.release()

        input_path.unlink(missing_ok=True)

        raise HTTPException(
            500,
            "Could not create temporary video."
        )

    frame_count = 0

    total_vehicles = 0

    total_potential_violations = 0

    total_plates = 0

    # Track video violation events to prevent duplicate evidence.
    video_event_state = []

    # Store evidence records captured during video analysis.
    video_evidence_records = []

    helmet_counts = {
        "Rider": 0,
        "Helmet": 0,
        "Plate": 0,
        "NoHelmet": 0
    }

    vehicle_counts = {
        "Car": 0,
        "Motorcycle": 0,
        "Bus": 0,
        "Truck": 0
    }

    try:

        while True:

            success, frame = capture.read()

            if not success:
                break

            (
                annotated,
                vehicle_result,
                helmet_result,
                plate_result
            ) = analyze_frame(
                frame,
                save_plate_crops=False,
                track=True
            )

            writer.write(annotated)

            frame_count += 1
            
                        # Capture potential No Helmet evidence from video frames.
            frame_evidence = capture_helmet_evidence(
                image=frame,
                annotated_image=annotated,
                vehicle_detections=vehicle_result["detections"],
                helmet_detections=helmet_result["detections"],
                plate_detections=plate_result["detections"],
                video_event_state=video_event_state,
                frame_index=frame_count,
                source_type="Video",
                video_timestamp_seconds=(frame_count - 1) / fps
            )

            video_evidence_records.extend(frame_evidence)

            total_plates += plate_result["total_plates"]

            for item in vehicle_result["detections"]:

                vehicle_counts[
                    item["vehicle_type"]
                ] += 1

                total_vehicles += 1

            for item in helmet_result["detections"]:

                helmet_counts[
                    item["class_name"]
                ] += 1

                if item["potential_violation"]:

                    total_potential_violations += 1

        capture.release()

        writer.release()

        input_path.unlink(missing_ok=True)

        if frame_count == 0:

            raise RuntimeError(
                "No readable video frames were found."
            )

        if (
            not temp_output_path.exists()
            or temp_output_path.stat().st_size == 0
        ):

            raise RuntimeError(
                "Temporary video was not created successfully."
            )

        # Convert OpenCV output into browser-compatible H.264 MP4.
        ffmpeg_command = [

            "ffmpeg",

            "-y",

            "-i",
            str(temp_output_path),

            "-c:v",
            "libx264",

            "-preset",
            "ultrafast",

            "-crf",
            "23",

            "-pix_fmt",
            "yuv420p",

            "-movflags",
            "+faststart",

            "-an",

            str(output_path)
        ]

        conversion = subprocess.run(
            ffmpeg_command,
            capture_output=True,
            text=True,
            timeout=600
        )

        if conversion.returncode != 0:

            raise RuntimeError(
                "FFmpeg conversion failed: "
                f"{conversion.stderr[-2000:]}"
            )

        if (
            not output_path.exists()
            or output_path.stat().st_size == 0
        ):

            raise RuntimeError(
                "Final H.264 video was not created."
            )

        temp_output_path.unlink(
            missing_ok=True
        )

        return {

            "status": "success",

            "message": "Video analysis completed.",
            
                        "captured_helmet_evidence": len(video_evidence_records),

            "helmet_violation_evidence": video_evidence_records,

            "processed_frames": frame_count,

            "total_plate_detections_across_frames": total_plates,

            "vehicle_detection_counts": vehicle_counts,

            "total_vehicle_detections_across_frames": total_vehicles,

            "helmet_detection_counts": helmet_counts,

            "potential_no_helmet_detections_across_frames":
                total_potential_violations,

            "annotated_video_url": (
                f"/results/{output_name}"
            )
        }

    except Exception as e:

        capture.release()

        writer.release()

        output_path.unlink(missing_ok=True)

        temp_output_path.unlink(missing_ok=True)

        input_path.unlink(missing_ok=True)

        raise HTTPException(
            500,
            f"Video analysis failed: {str(e)}"
        )
