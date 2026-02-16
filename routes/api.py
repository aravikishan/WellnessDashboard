"""REST API routes for WellnessDashboard.

Endpoints for user profiles, health metrics, wellness goals,
dashboard data, wellness scores, and trend data.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from models.database import get_db
from models.schemas import UserProfile, HealthMetric, WellnessGoal, DailyLog
from services.wellness_engine import WellnessEngine
from services.goal_tracker import GoalTracker

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["api"])


# --------------- Pydantic request / response models ---------------

class ProfileCreate(BaseModel):
    """Request model for creating a user profile."""
    first_name: str
    last_name: str
    email: str
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    activity_level: str = "moderately_active"


class ProfileUpdate(BaseModel):
    """Request model for updating a user profile."""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    activity_level: Optional[str] = None
    avatar_color: Optional[str] = None


class MetricCreate(BaseModel):
    """Request model for logging daily health metrics."""
    user_id: str
    date: Optional[str] = None
    steps: int = 0
    water_glasses: int = 0
    sleep_hours: float = 0.0
    weight_kg: Optional[float] = None
    calories: int = 0
    mood: int = Field(default=3, ge=1, le=5)
    exercise_minutes: int = 0
    notes: Optional[str] = None


class GoalCreate(BaseModel):
    """Request model for creating a wellness goal."""
    user_id: str
    goal_type: str
    target_value: float
    unit: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class GoalUpdate(BaseModel):
    """Request model for updating a goal."""
    target_value: Optional[float] = None
    is_active: Optional[bool] = None


# --------------- Health Check ---------------

@router.get("/health")
def health_check():
    """API health check endpoint."""
    return {
        "status": "ok",
        "app": "WellnessDashboard",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# --------------- Profiles ---------------

@router.post("/profiles", status_code=201)
def create_profile(data: ProfileCreate, db: Session = Depends(get_db)):
    """Create a new user profile."""
    existing = db.query(UserProfile).filter(
        UserProfile.email == data.email
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    profile = UserProfile(**data.model_dump())
    db.add(profile)
    db.commit()
    db.refresh(profile)
    logger.info("Created profile for: %s %s", profile.first_name, profile.last_name)
    return profile.to_dict()


@router.get("/profiles")
def list_profiles(
    search: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """List all user profiles with optional search."""
    query = db.query(UserProfile).filter(UserProfile.is_active == True)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (UserProfile.first_name.ilike(pattern))
            | (UserProfile.last_name.ilike(pattern))
            | (UserProfile.email.ilike(pattern))
        )
    query = query.order_by(UserProfile.created_at.desc())
    profiles = query.offset(offset).limit(limit).all()
    return {
        "profiles": [p.to_dict() for p in profiles],
        "count": len(profiles),
    }


@router.get("/profiles/{profile_id}")
def get_profile(profile_id: str, db: Session = Depends(get_db)):
    """Get a single user profile by ID."""
    profile = db.query(UserProfile).filter(
        UserProfile.id == profile_id
    ).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile.to_dict()


@router.put("/profiles/{profile_id}")
def update_profile(
    profile_id: str, data: ProfileUpdate, db: Session = Depends(get_db)
):
    """Update a user profile."""
    profile = db.query(UserProfile).filter(
        UserProfile.id == profile_id
    ).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return profile.to_dict()


# --------------- Health Metrics ---------------

@router.post("/metrics", status_code=201)
def log_metric(data: MetricCreate, db: Session = Depends(get_db)):
    """Log daily health metrics for a user."""
    user = db.query(UserProfile).filter(
        UserProfile.id == data.user_id
    ).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    date_str = data.date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Check if a metric already exists for this user and date
    existing = db.query(HealthMetric).filter(
        HealthMetric.user_id == data.user_id,
        HealthMetric.date == date_str,
    ).first()

    if existing:
        # Update existing metric
        existing.steps = data.steps
        existing.water_glasses = data.water_glasses
        existing.sleep_hours = data.sleep_hours
        existing.weight_kg = data.weight_kg
        existing.calories = data.calories
        existing.mood = data.mood
        existing.exercise_minutes = data.exercise_minutes
        existing.notes = data.notes
        db.commit()
        db.refresh(existing)
        logger.info("Updated metrics for user %s on %s", data.user_id, date_str)

        # Update user weight if provided
        if data.weight_kg:
            user.weight_kg = data.weight_kg
            db.commit()

        return existing.to_dict()

    metric = HealthMetric(
        user_id=data.user_id,
        date=date_str,
        steps=data.steps,
        water_glasses=data.water_glasses,
        sleep_hours=data.sleep_hours,
        weight_kg=data.weight_kg,
        calories=data.calories,
        mood=data.mood,
        exercise_minutes=data.exercise_minutes,
        notes=data.notes,
    )
    db.add(metric)
    db.commit()
    db.refresh(metric)
    logger.info("Logged metrics for user %s on %s", data.user_id, date_str)

    # Update user weight if provided
    if data.weight_kg:
        user.weight_kg = data.weight_kg
        db.commit()

    return metric.to_dict()


@router.get("/metrics")
def list_metrics(
    user_id: str,
    days: int = Query(default=30, le=365),
    db: Session = Depends(get_db),
):
    """Get health metrics for a user over the specified number of days."""
    from datetime import timedelta
    end_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    start_dt = datetime.now(timezone.utc) - timedelta(days=days)
    start_date = start_dt.strftime("%Y-%m-%d")

    metrics = (
        db.query(HealthMetric)
        .filter(
            HealthMetric.user_id == user_id,
            HealthMetric.date >= start_date,
            HealthMetric.date <= end_date,
        )
        .order_by(HealthMetric.date.desc())
        .all()
    )
    return {
        "metrics": [m.to_dict() for m in metrics],
        "count": len(metrics),
        "period_days": days,
    }


@router.get("/metrics/{metric_id}")
def get_metric(metric_id: str, db: Session = Depends(get_db)):
    """Get a single metric entry by ID."""
    metric = db.query(HealthMetric).filter(
        HealthMetric.id == metric_id
    ).first()
    if not metric:
        raise HTTPException(status_code=404, detail="Metric not found")
    return metric.to_dict()


# --------------- Wellness Goals ---------------

@router.post("/goals", status_code=201)
def create_goal(data: GoalCreate, db: Session = Depends(get_db)):
    """Create or update a wellness goal."""
    user = db.query(UserProfile).filter(
        UserProfile.id == data.user_id
    ).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    tracker = GoalTracker(db)
    goal = tracker.create_goal(
        user_id=data.user_id,
        goal_type=data.goal_type,
        target_value=data.target_value,
        unit=data.unit or "",
        start_date=data.start_date,
        end_date=data.end_date,
    )
    return goal.to_dict()


@router.get("/goals")
def list_goals(
    user_id: str,
    active_only: bool = True,
    db: Session = Depends(get_db),
):
    """Get wellness goals for a user."""
    tracker = GoalTracker(db)
    if active_only:
        goals = tracker.get_active_goals(user_id)
    else:
        goals = tracker.get_all_goals(user_id)
    return {
        "goals": [g.to_dict() for g in goals],
        "count": len(goals),
    }


@router.put("/goals/{goal_id}")
def update_goal(
    goal_id: str, data: GoalUpdate, db: Session = Depends(get_db)
):
    """Update a wellness goal."""
    goal = db.query(WellnessGoal).filter(
        WellnessGoal.id == goal_id
    ).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(goal, field, value)

    db.commit()
    db.refresh(goal)
    return goal.to_dict()


@router.delete("/goals/{goal_id}")
def delete_goal(goal_id: str, db: Session = Depends(get_db)):
    """Deactivate a wellness goal."""
    tracker = GoalTracker(db)
    success = tracker.deactivate_goal(goal_id)
    if not success:
        raise HTTPException(status_code=404, detail="Goal not found")
    return {"status": "deactivated", "goal_id": goal_id}


# --------------- Dashboard ---------------

@router.get("/dashboard/{user_id}")
def get_dashboard(user_id: str, db: Session = Depends(get_db)):
    """Get comprehensive dashboard data for a user.

    Returns wellness score, today's metrics, goal progress,
    streaks, and weekly summary.
    """
    engine = WellnessEngine(db)
    data = engine.get_dashboard_data(user_id)
    if "error" in data:
        raise HTTPException(status_code=404, detail=data["error"])
    return data


# --------------- Wellness Score ---------------

@router.get("/score/{user_id}")
def get_wellness_score(
    user_id: str,
    date: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Calculate and return the wellness score for a user."""
    engine = WellnessEngine(db)
    result = engine.compute_score_for_user(user_id, date)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/score/{user_id}/history")
def get_score_history(
    user_id: str,
    days: int = Query(default=30, le=365),
    db: Session = Depends(get_db),
):
    """Get wellness score history for a user."""
    engine = WellnessEngine(db)
    history = engine.get_score_history(user_id, days)
    return {"scores": history, "count": len(history)}


# --------------- Trends ---------------

@router.get("/trends/{user_id}")
def get_trends(
    user_id: str,
    days: int = Query(default=30, le=365),
    db: Session = Depends(get_db),
):
    """Get metric trends for charting."""
    engine = WellnessEngine(db)
    trends = engine.get_metric_trends(user_id, days)
    return trends


# --------------- Summaries ---------------

@router.get("/summary/{user_id}/weekly")
def get_weekly_summary(user_id: str, db: Session = Depends(get_db)):
    """Get weekly average metrics and goal summary."""
    engine = WellnessEngine(db)
    summary = engine.get_summary(user_id, 7)

    tracker = GoalTracker(db)
    goal_summary = tracker.get_weekly_summary(user_id)

    return {
        "metrics_summary": summary,
        "goal_summary": goal_summary,
    }


@router.get("/summary/{user_id}/monthly")
def get_monthly_summary(user_id: str, db: Session = Depends(get_db)):
    """Get monthly average metrics and goal summary."""
    engine = WellnessEngine(db)
    summary = engine.get_summary(user_id, 30)

    tracker = GoalTracker(db)
    goal_summary = tracker.get_monthly_summary(user_id)

    return {
        "metrics_summary": summary,
        "goal_summary": goal_summary,
    }


# --------------- Streaks ---------------

@router.get("/streaks/{user_id}")
def get_streaks(user_id: str, db: Session = Depends(get_db)):
    """Get streak data for all active goals."""
    tracker = GoalTracker(db)
    streaks = tracker.get_all_streaks(user_id)
    return {"streaks": streaks, "count": len(streaks)}


# --------------- Goal Progress ---------------

@router.get("/progress/{user_id}")
def get_goal_progress(
    user_id: str,
    date: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Get progress for all active goals on a specific date."""
    tracker = GoalTracker(db)
    progress = tracker.get_goal_progress(user_id, date)
    return {"progress": progress, "count": len(progress)}


# --------------- BMI Calculator ---------------

@router.get("/bmi")
def calculate_bmi(
    height_cm: float = Query(..., gt=0),
    weight_kg: float = Query(..., gt=0),
):
    """Calculate BMI from height and weight."""
    height_m = height_cm / 100.0
    bmi = round(weight_kg / (height_m * height_m), 1)

    if bmi < 18.5:
        category = "underweight"
    elif bmi < 25.0:
        category = "normal"
    elif bmi < 30.0:
        category = "overweight"
    else:
        category = "obese"

    return {
        "bmi": bmi,
        "category": category,
        "height_cm": height_cm,
        "weight_kg": weight_kg,
    }
