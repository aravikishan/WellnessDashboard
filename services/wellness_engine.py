"""Wellness score calculation engine.

Computes a composite wellness score (0-100) from six dimensions:
  - BMI score (25%): How close the user's BMI is to the ideal range
  - Activity score (20%): Based on daily steps and exercise minutes
  - Sleep score (20%): Based on sleep hours relative to ideal range
  - Hydration score (15%): Based on water intake
  - Mood score (10%): Based on average mood rating
  - Goal completion score (10%): Percentage of active goals met
"""

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from models.schemas import (
    UserProfile, HealthMetric, WellnessGoal, WellnessScore, DailyLog,
)
import config

logger = logging.getLogger(__name__)


class WellnessEngine:
    """Calculate and manage wellness scores for users."""

    def __init__(self, db: Session):
        self.db = db
        self.weights = config.WELLNESS_SCORE_WEIGHTS

    # ------------------------------------------------------------------ BMI
    def calculate_bmi(self, height_cm: float, weight_kg: float) -> float:
        """Calculate BMI from height (cm) and weight (kg)."""
        if height_cm <= 0 or weight_kg <= 0:
            return 0.0
        height_m = height_cm / 100.0
        return round(weight_kg / (height_m * height_m), 1)

    def get_bmi_category(self, bmi: float) -> str:
        """Return the BMI category label."""
        if bmi < 18.5:
            return "underweight"
        if bmi < 25.0:
            return "normal"
        if bmi < 30.0:
            return "overweight"
        return "obese"

    def score_bmi(self, bmi: float | None) -> float:
        """Score BMI on a 0-100 scale.

        Perfect score if BMI is in 18.5-24.9 range.
        Score decreases linearly as BMI deviates from ideal range.
        """
        if bmi is None or bmi <= 0:
            return 50.0  # neutral default
        ideal_min = config.IDEAL_RANGES["bmi"]["min"]
        ideal_max = config.IDEAL_RANGES["bmi"]["max"]
        if ideal_min <= bmi <= ideal_max:
            return 100.0
        if bmi < ideal_min:
            deviation = ideal_min - bmi
            penalty = min(deviation * 8.0, 80.0)
            return max(100.0 - penalty, 10.0)
        # bmi > ideal_max
        deviation = bmi - ideal_max
        penalty = min(deviation * 6.0, 80.0)
        return max(100.0 - penalty, 10.0)

    # ------------------------------------------------------------- Activity
    def score_activity(
        self, steps: int, exercise_minutes: int
    ) -> float:
        """Score activity level on a 0-100 scale.

        Based on steps (60% weight) and exercise minutes (40% weight).
        """
        # Steps scoring
        step_target = config.IDEAL_RANGES["steps"]["min"]
        step_max = config.IDEAL_RANGES["steps"]["max"]
        if steps >= step_max:
            step_score = 100.0
        elif steps >= step_target:
            step_score = 80.0 + 20.0 * (steps - step_target) / max(step_max - step_target, 1)
        elif steps > 0:
            step_score = 80.0 * steps / max(step_target, 1)
        else:
            step_score = 0.0

        # Exercise scoring
        ex_target = config.IDEAL_RANGES["exercise_minutes"]["min"]
        ex_max = config.IDEAL_RANGES["exercise_minutes"]["max"]
        if exercise_minutes >= ex_max:
            ex_score = 100.0
        elif exercise_minutes >= ex_target:
            ex_score = 80.0 + 20.0 * (exercise_minutes - ex_target) / max(ex_max - ex_target, 1)
        elif exercise_minutes > 0:
            ex_score = 80.0 * exercise_minutes / max(ex_target, 1)
        else:
            ex_score = 0.0

        return round(step_score * 0.6 + ex_score * 0.4, 1)

    # --------------------------------------------------------------- Sleep
    def score_sleep(self, sleep_hours: float) -> float:
        """Score sleep quality on a 0-100 scale.

        Ideal range: 7-9 hours. Score decreases outside this range.
        """
        ideal_min = config.IDEAL_RANGES["sleep_hours"]["min"]
        ideal_max = config.IDEAL_RANGES["sleep_hours"]["max"]
        if ideal_min <= sleep_hours <= ideal_max:
            return 100.0
        if sleep_hours < ideal_min:
            if sleep_hours <= 0:
                return 0.0
            ratio = sleep_hours / ideal_min
            return round(max(ratio * 100.0, 5.0), 1)
        # Oversleeping penalty (gentler)
        excess = sleep_hours - ideal_max
        penalty = min(excess * 10.0, 50.0)
        return round(max(100.0 - penalty, 20.0), 1)

    # ----------------------------------------------------------- Hydration
    def score_hydration(self, water_glasses: int) -> float:
        """Score hydration on a 0-100 scale.

        Target: 8+ glasses of water per day.
        """
        target = config.IDEAL_RANGES["water_glasses"]["min"]
        maximum = config.IDEAL_RANGES["water_glasses"]["max"]
        if water_glasses >= maximum:
            return 100.0
        if water_glasses >= target:
            return 80.0 + 20.0 * (water_glasses - target) / max(maximum - target, 1)
        if water_glasses > 0:
            return round(80.0 * water_glasses / max(target, 1), 1)
        return 0.0

    # ---------------------------------------------------------------- Mood
    def score_mood(self, mood: int | float) -> float:
        """Score mood on a 0-100 scale. Mood is 1-5."""
        if mood < 1:
            mood = 1
        if mood > 5:
            mood = 5
        return round((mood - 1) / 4.0 * 100.0, 1)

    # --------------------------------------------------- Goal Completion
    def score_goal_completion(
        self, goals_met: int, goals_total: int
    ) -> float:
        """Score based on percentage of goals met today."""
        if goals_total <= 0:
            return 75.0  # neutral if no goals set
        return round((goals_met / goals_total) * 100.0, 1)

    # ------------------------------------------------ Composite Score
    def compute_wellness_score(
        self,
        bmi: float | None,
        steps: int,
        exercise_minutes: int,
        sleep_hours: float,
        water_glasses: int,
        mood: int,
        goals_met: int,
        goals_total: int,
    ) -> dict:
        """Compute the composite wellness score and return breakdown."""
        bmi_s = self.score_bmi(bmi)
        activity_s = self.score_activity(steps, exercise_minutes)
        sleep_s = self.score_sleep(sleep_hours)
        hydration_s = self.score_hydration(water_glasses)
        mood_s = self.score_mood(mood)
        goal_s = self.score_goal_completion(goals_met, goals_total)

        overall = (
            bmi_s * self.weights["bmi"]
            + activity_s * self.weights["activity"]
            + sleep_s * self.weights["sleep"]
            + hydration_s * self.weights["hydration"]
            + mood_s * self.weights["mood"]
            + goal_s * self.weights["goal_completion"]
        )
        overall = round(min(max(overall, 0.0), 100.0), 1)

        return {
            "overall_score": overall,
            "bmi_score": round(bmi_s, 1),
            "activity_score": round(activity_s, 1),
            "sleep_score": round(sleep_s, 1),
            "hydration_score": round(hydration_s, 1),
            "mood_score": round(mood_s, 1),
            "goal_score": round(goal_s, 1),
            "weights": self.weights,
        }

    # ------------------------------------------- Compute for User + Date
    def compute_score_for_user(
        self, user_id: str, date_str: str | None = None
    ) -> dict:
        """Compute wellness score for a user on a given date.

        Fetches the latest metric entry for the date and the user's profile
        to calculate all sub-scores.
        """
        if date_str is None:
            date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        user = self.db.query(UserProfile).filter(
            UserProfile.id == user_id
        ).first()
        if not user:
            return {"error": "User not found", "overall_score": 0}

        # Get metrics for the date
        metric = self.db.query(HealthMetric).filter(
            HealthMetric.user_id == user_id,
            HealthMetric.date == date_str,
        ).order_by(HealthMetric.created_at.desc()).first()

        if not metric:
            return {
                "overall_score": 0,
                "message": "No metrics logged for this date",
                "date": date_str,
                "user_id": user_id,
            }

        # Calculate goals met
        goals = self.db.query(WellnessGoal).filter(
            WellnessGoal.user_id == user_id,
            WellnessGoal.is_active == True,
        ).all()

        goals_met = 0
        goals_total = len(goals)
        for goal in goals:
            if self._is_goal_met(goal, metric):
                goals_met += 1

        bmi_val = user.bmi
        # If today has a weight entry, recalculate BMI with it
        if metric.weight_kg and user.height_cm:
            height_m = user.height_cm / 100.0
            bmi_val = round(metric.weight_kg / (height_m * height_m), 1)

        result = self.compute_wellness_score(
            bmi=bmi_val,
            steps=metric.steps or 0,
            exercise_minutes=metric.exercise_minutes or 0,
            sleep_hours=metric.sleep_hours or 0.0,
            water_glasses=metric.water_glasses or 0,
            mood=metric.mood or 3,
            goals_met=goals_met,
            goals_total=goals_total,
        )

        result["date"] = date_str
        result["user_id"] = user_id
        result["bmi"] = bmi_val
        result["bmi_category"] = self.get_bmi_category(bmi_val) if bmi_val else "unknown"

        # Save the score to the database
        self._save_score(user_id, date_str, result)

        return result

    def _is_goal_met(self, goal: WellnessGoal, metric: HealthMetric) -> bool:
        """Check if a metric entry meets a specific goal."""
        goal_type = goal.goal_type.lower()
        target = goal.target_value

        if goal_type == "steps":
            return (metric.steps or 0) >= target
        if goal_type == "water" or goal_type == "water_glasses":
            return (metric.water_glasses or 0) >= target
        if goal_type == "sleep" or goal_type == "sleep_hours":
            return (metric.sleep_hours or 0.0) >= target
        if goal_type == "calories":
            # For calories, meeting the goal means staying at or below target
            cal = metric.calories or 0
            return 0 < cal <= target
        if goal_type == "exercise" or goal_type == "exercise_minutes":
            return (metric.exercise_minutes or 0) >= target
        return False

    def _save_score(self, user_id: str, date_str: str, result: dict) -> None:
        """Save or update the wellness score record."""
        existing = self.db.query(WellnessScore).filter(
            WellnessScore.user_id == user_id,
            WellnessScore.date == date_str,
        ).first()

        breakdown_json = json.dumps({
            k: v for k, v in result.items()
            if k not in ("date", "user_id", "error", "message")
        })

        if existing:
            existing.overall_score = result["overall_score"]
            existing.bmi_score = result.get("bmi_score", 0)
            existing.activity_score = result.get("activity_score", 0)
            existing.sleep_score = result.get("sleep_score", 0)
            existing.hydration_score = result.get("hydration_score", 0)
            existing.mood_score = result.get("mood_score", 0)
            existing.goal_score = result.get("goal_score", 0)
            existing.breakdown = breakdown_json
        else:
            score = WellnessScore(
                user_id=user_id,
                date=date_str,
                overall_score=result["overall_score"],
                bmi_score=result.get("bmi_score", 0),
                activity_score=result.get("activity_score", 0),
                sleep_score=result.get("sleep_score", 0),
                hydration_score=result.get("hydration_score", 0),
                mood_score=result.get("mood_score", 0),
                goal_score=result.get("goal_score", 0),
                breakdown=breakdown_json,
            )
            self.db.add(score)
        self.db.commit()

    # ------------------------------------------------ Score History
    def get_score_history(
        self, user_id: str, days: int = 30
    ) -> list[dict]:
        """Get wellness score history for a user over N days."""
        scores = (
            self.db.query(WellnessScore)
            .filter(WellnessScore.user_id == user_id)
            .order_by(WellnessScore.date.desc())
            .limit(days)
            .all()
        )
        return [s.to_dict() for s in reversed(scores)]

    # -------------------------------------------- Trend Data
    def get_metric_trends(
        self, user_id: str, days: int = 30
    ) -> dict:
        """Get metric trends over N days for charting."""
        end_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        start_dt = datetime.now(timezone.utc) - timedelta(days=days)
        start_date = start_dt.strftime("%Y-%m-%d")

        metrics = (
            self.db.query(HealthMetric)
            .filter(
                HealthMetric.user_id == user_id,
                HealthMetric.date >= start_date,
                HealthMetric.date <= end_date,
            )
            .order_by(HealthMetric.date.asc())
            .all()
        )

        trends = {
            "dates": [],
            "steps": [],
            "water_glasses": [],
            "sleep_hours": [],
            "weight_kg": [],
            "calories": [],
            "mood": [],
            "exercise_minutes": [],
        }

        for m in metrics:
            trends["dates"].append(m.date)
            trends["steps"].append(m.steps or 0)
            trends["water_glasses"].append(m.water_glasses or 0)
            trends["sleep_hours"].append(m.sleep_hours or 0.0)
            trends["weight_kg"].append(m.weight_kg)
            trends["calories"].append(m.calories or 0)
            trends["mood"].append(m.mood or 3)
            trends["exercise_minutes"].append(m.exercise_minutes or 0)

        return trends

    # -------------------------------------------- Weekly / Monthly Summary
    def get_summary(
        self, user_id: str, days: int = 7
    ) -> dict:
        """Calculate average metrics over a given period."""
        end_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        start_dt = datetime.now(timezone.utc) - timedelta(days=days)
        start_date = start_dt.strftime("%Y-%m-%d")

        metrics = (
            self.db.query(HealthMetric)
            .filter(
                HealthMetric.user_id == user_id,
                HealthMetric.date >= start_date,
                HealthMetric.date <= end_date,
            )
            .all()
        )

        if not metrics:
            return {
                "period_days": days,
                "entries": 0,
                "message": "No data for this period",
            }

        count = len(metrics)
        total_steps = sum(m.steps or 0 for m in metrics)
        total_water = sum(m.water_glasses or 0 for m in metrics)
        total_sleep = sum(m.sleep_hours or 0.0 for m in metrics)
        total_calories = sum(m.calories or 0 for m in metrics)
        total_exercise = sum(m.exercise_minutes or 0 for m in metrics)
        total_mood = sum(m.mood or 3 for m in metrics)
        weights = [m.weight_kg for m in metrics if m.weight_kg]

        return {
            "period_days": days,
            "entries": count,
            "avg_steps": round(total_steps / count),
            "avg_water_glasses": round(total_water / count, 1),
            "avg_sleep_hours": round(total_sleep / count, 1),
            "avg_calories": round(total_calories / count),
            "avg_exercise_minutes": round(total_exercise / count),
            "avg_mood": round(total_mood / count, 1),
            "total_steps": total_steps,
            "total_exercise_minutes": total_exercise,
            "avg_weight_kg": round(sum(weights) / len(weights), 1) if weights else None,
            "weight_change": round(weights[-1] - weights[0], 1) if len(weights) >= 2 else None,
            "best_steps_day": max((m.date for m in metrics), key=lambda d: next(
                (mm.steps or 0 for mm in metrics if mm.date == d), 0
            )),
            "best_mood_day": max((m.date for m in metrics), key=lambda d: next(
                (mm.mood or 0 for mm in metrics if mm.date == d), 0
            )),
        }

    # ---------------------------------------- Dashboard Data
    def get_dashboard_data(self, user_id: str) -> dict:
        """Compile full dashboard data for a user."""
        user = self.db.query(UserProfile).filter(
            UserProfile.id == user_id
        ).first()
        if not user:
            return {"error": "User not found"}

        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # Today's score
        score_data = self.compute_score_for_user(user_id, today)

        # Today's metrics
        today_metric = self.db.query(HealthMetric).filter(
            HealthMetric.user_id == user_id,
            HealthMetric.date == today,
        ).order_by(HealthMetric.created_at.desc()).first()

        # Active goals with progress
        from services.goal_tracker import GoalTracker
        tracker = GoalTracker(self.db)
        goal_progress = tracker.get_goal_progress(user_id, today)
        streaks = tracker.get_all_streaks(user_id)

        # Weekly summary
        weekly = self.get_summary(user_id, 7)

        # Score history (7 days)
        score_history = self.get_score_history(user_id, 7)

        return {
            "user": user.to_dict(),
            "score": score_data,
            "today_metrics": today_metric.to_dict() if today_metric else None,
            "goal_progress": goal_progress,
            "streaks": streaks,
            "weekly_summary": weekly,
            "score_history": score_history,
            "date": today,
        }
