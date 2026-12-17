
from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Violation(Base):
    __tablename__ = "violations"

    id = Column(Integer, primary_key=True, index=True)

    vehicle_type = Column(String, nullable=False)
    violation_type = Column(String, nullable=False)

    number_plate = Column(String, nullable=True)

    vehicle_image = Column(String, nullable=True)
    person_image = Column(String, nullable=True)
    plate_image = Column(String, nullable=True)
    evidence_image = Column(String, nullable=True)

    confidence = Column(Float, nullable=True)

    review_status = Column(
        String,
        default="pending",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
