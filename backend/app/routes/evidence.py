
from pathlib import Path
import json
import re

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Literal

router = APIRouter()

BASE_DIR = Path(__file__).resolve().parents[2]
RESULT_DIR = BASE_DIR / "results"
EVIDENCE_DIR = RESULT_DIR / "evidence"


class ReviewUpdate(BaseModel):
    review_status: Literal["Approved", "Rejected", "Pending Review"]


def load_record(record_path: Path):
    try:
        with record_path.open("r", encoding="utf-8") as file:
            record = json.load(file)

        # Build URLs for saved evidence files.
        for field in (
            "evidence_image",
            "rider_image",
            "vehicle_image",
            "plate_image",
        ):
            relative_path = record.get(field)
            if relative_path:
                record[field + "_url"] = f"/results/{relative_path}"

        return record

    except (OSError, json.JSONDecodeError):
        return None


@router.get("/")
def get_all_evidence():
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    records = []

    for record_path in EVIDENCE_DIR.glob("*/record.json"):
        record = load_record(record_path)

        if record:
            records.append(record)

    records.sort(
        key=lambda item: item.get("timestamp", ""),
        reverse=True
    )

    return {
        "status": "success",
        "total_evidence": len(records),
        "evidence": records
    }


@router.get("/{evidence_id}")
def get_evidence(evidence_id: str):
    if not re.fullmatch(r"[a-fA-F0-9]{32}", evidence_id):
        raise HTTPException(status_code=400, detail="Invalid evidence ID")

    record_path = EVIDENCE_DIR / evidence_id / "record.json"

    if not record_path.is_file():
        raise HTTPException(status_code=404, detail="Evidence not found")

    record = load_record(record_path)

    if record is None:
        raise HTTPException(status_code=500, detail="Could not read evidence record")

    return {
        "status": "success",
        "evidence": record
    }


@router.patch("/{evidence_id}/review")
def update_evidence_review(
    evidence_id: str,
    update: ReviewUpdate
):
    if not re.fullmatch(r"[a-fA-F0-9]{32}", evidence_id):
        raise HTTPException(status_code=400, detail="Invalid evidence ID")

    record_path = EVIDENCE_DIR / evidence_id / "record.json"

    if not record_path.is_file():
        raise HTTPException(status_code=404, detail="Evidence not found")

    record = load_record(record_path)

    if record is None:
        raise HTTPException(status_code=500, detail="Could not read evidence record")

    record["review_status"] = update.review_status

    try:
        with record_path.open("w", encoding="utf-8") as file:
            json.dump(record, file, indent=4)
    except OSError:
        raise HTTPException(
            status_code=500,
            detail="Could not update evidence record"
        )

    return {
        "status": "success",
        "message": "Evidence review status updated.",
        "evidence_id": evidence_id,
        "review_status": update.review_status
    }
