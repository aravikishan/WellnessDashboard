"""SQLAlchemy ORM models for WellnessDashboard.

Models: UserProfile, HealthMetric, WellnessGoal, DailyLog, WellnessScore
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Integer, Float, Text, Boolean,
    DateTime, Date, ForeignKey,
)
from sqlalchemy.orm import relationship

from models.database import Base


def _generate_id() -> str:
    """Generate a short unique identifier."""
    return uuid.uuid4().hex[:12]


def _utcnow() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


class UserProfile(Base):
    """User profile with physical attributes and preferences."""

    __tablename__ = "user_profiles"

    id = Column(String(12), primary_key=True, default=_generate_id)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    date_of_birth = Column(String(10), nullable=True)   # YYYY-MM-DD
    gender = Column(String(30), nullable=True)
    height_cm = Column(Float, nullable=True)             # height in cm
    weight_kg = Column(Float, nullable=True)             # current weight in kg
    activity_level = Column(String(30), default="moderately_active")
    avatar_color = Column(String(20), default="#4A90D9")
    timezone_str = Column(String(50), default="UTC")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    metrics = relationship("HealthMetric", back_populates="user", lazy="dynamic")
    goals = relationship("WellnessGoal", back_populates="user", lazy="dynamic")
    daily_logs = relationship("DailyLog", back_populates="user", lazy="dynamic")
    scores = relationship("WellnessScore", back_populates="user", lazy="dynamic")

    @property
    def full_name(self) -> str:
        """Return the user full name."""
        return f"{self.first_name} {self.last_name}"

    @property
    def age(self) -> int | None:
        """Calculate age from date of birth."""
        if not self.date_of_birth:
            return None
        try:
            dob = datetime.strptime(self.date_of_birth, "%Y-%m-%d")
            today = datetime.now(timezone.utc)
            years = today.year - dob.year
            if (today.month, today.day) < (dob.month, dob.day):
                years -= 1
            return years
        except (ValueError, TypeError):
            return None

    @property
    def bmi(self) -> float | None:
        """Calculate BMI from height and weight."""
        if not self.height_cm or not self.weight_kg:
            return None
        if self.height_cm <= 0:
            return None
        height_m = self.height_cm / 100.0
        return round(self.weight_kg / (height_m * height_m), 1)

    @property
    def bmi_category(self) -> str:
        """Return BMI category string."""
        bmi_val = self.bmi
        if bmi_val is None:
            return "unknown"
        if bmi_val < 18.5:
            return "underweight"
        if bmi_val < 25.0:
            return "normal"
        if bmi_val < 30.0:
            return "overweight"
        return "obese"

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "email": self.email,
            "date_of_birth": self.date_of_birth,
            "gender": self.gender,
            "height_cm": self.height_cm,
            "weight_kg": self.weight_kg,
            "activity_level": self.activity_level,
            "avatar_color": self.avatar_color,
            "timezone_str": self.timezone_str,
            "age": self.age,
            "bmi": self.bmi,
            "bmi_category": self.bmi_category,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class HealthMetric(Base):
    """Daily health metric entry: steps, water, sleep, weight, etc."""

    __tablename__ = "health_metrics"

    id = Column(String(12), primary_key=True, default=_generate_id)
    user_id = Column(String(12), ForeignKey("user_profiles.id"), nullable=False)
    date = Column(String(10), nullable=False)           # YYYY-MM-DD
    steps = Column(Integer, default=0)
    water_glasses = Column(Integer, default=0)
    sleep_hours = Column(Float, default=0.0)
    weight_kg = Column(Float, nullable=True)
    calories = Column(Integer, default=0)
    mood = Column(Integer, default=3)                    # 1-5 scale
    exercise_minutes = Column(Integer, default=0)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    user = relationship("UserProfile", back_populates="metrics")

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "date": self.date,
            "steps": self.steps,
            "water_glasses": self.water_glasses,
            "sleep_hours": self.sleep_hours,
            "weight_kg": self.weight_kg,
            "calories": self.calories,
            "mood": self.mood,
            "exercise_minutes": self.exercise_minutes,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class WellnessGoal(Base):
    """User wellness goal with target values."""

    __tablename__ = "wellness_goals"

    id = Column(String(12), primary_key=True, default=_generate_id)
    user_id = Column(String(12), ForeignKey("user_profiles.id"), nullable=False)
    goal_type = Column(String(30), nullable=False)      # steps, water, sleep, calories, exercise
    target_value = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)            # steps, glasses, hours, kcal, minutes
    is_active = Column(Boolean, default=True)
    start_date = Column(String(10), nullable=True)       # YYYY-MM-DD
    end_date = Column(String(10), nullable=True)         # YYYY-MM-DD
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    user = relationship("UserProfile", back_populates="goals")

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "goal_type": self.goal_type,
            "target_value": self.target_value,
            "unit": self.unit,
            "is_active": self.is_active,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class DailyLog(Base):
    """Aggregated daily log summarizing a user's day."""

    __tablename__ = "daily_logs"

    id = Column(String(12), primary_key=True, default=_generate_id)
    user_id = Column(String(12), ForeignKey("user_profiles.id"), nullable=False)
    date = Column(String(10), nullable=False)           # YYYY-MM-DD
    total_steps = Column(Integer, default=0)
    total_water = Column(Integer, default=0)
    total_sleep = Column(Float, default=0.0)
    total_calories = Column(Integer, default=0)
    total_exercise = Column(Integer, default=0)
    avg_mood = Column(Float, default=3.0)
    weight_kg = Column(Float, nullable=True)
    goals_met = Column(Integer, default=0)
    goals_total = Column(Integer, default=0)
    wellness_score = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    # Relationships
    user = relationship("UserProfile", back_populates="daily_logs")

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "date": self.date,
            "total_steps": self.total_steps,
            "total_water": self.total_water,
            "total_sleep": self.total_sleep,
            "total_calories": self.total_calories,
            "total_exercise": self.total_exercise,
            "avg_mood": self.avg_mood,
            "weight_kg": self.weight_kg,
            "goals_met": self.goals_met,
            "goals_total": self.goals_total,
            "wellness_score": self.wellness_score,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class WellnessScore(Base):
    """Computed wellness score for a user on a given date."""

    __tablename__ = "wellness_scores"

    id = Column(String(12), primary_key=True, default=_generate_id)
    user_id = Column(String(12), ForeignKey("user_profiles.id"), nullable=False)
    date = Column(String(10), nullable=False)           # YYYY-MM-DD
    overall_score = Column(Float, default=0.0)          # 0-100
    bmi_score = Column(Float, default=0.0)
    activity_score = Column(Float, default=0.0)
    sleep_score = Column(Float, default=0.0)
    hydration_score = Column(Float, default=0.0)
    mood_score = Column(Float, default=0.0)
    goal_score = Column(Float, default=0.0)
    breakdown = Column(Text, nullable=True)              # JSON breakdown
    created_at = Column(DateTime, default=_utcnow)

    # Relationships
    user = relationship("UserProfile", back_populates="scores")

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        import json as _json
        breakdown_data = {}
        if self.breakdown:
            try:
                breakdown_data = _json.loads(self.breakdown)
            except (ValueError, TypeError):
                pass
        return {
            "id": self.id,
            "user_id": self.user_id,
            "date": self.date,
            "overall_score": self.overall_score,
            "bmi_score": self.bmi_score,
            "activity_score": self.activity_score,
            "sleep_score": self.sleep_score,
            "hydration_score": self.hydration_score,
            "mood_score": self.mood_score,
            "goal_score": self.goal_score,
            "breakdown": breakdown_data,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
