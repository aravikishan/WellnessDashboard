"""Goal tracking service.

Manages daily wellness goals, tracks progress against targets,
calculates consecutive-day streaks, and generates weekly/monthly summaries.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from models.schemas import WellnessGoal, HealthMetric, UserProfile
import config

logger = logging.getLogger(__name__)


class GoalTracker:
    """Track and manage wellness goals for users."""

    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------- Goal CRUD
    def create_goal(
        self,
        user_id: str,
        goal_type: str,
        target_value: float,
        unit: str = "",
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> WellnessGoal:
        """Create a new wellness goal for a user."""
        if not unit:
            unit = self._default_unit(goal_type)
        if not start_date:
            start_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # Deactivate existing goals of the same type
        existing = self.db.query(WellnessGoal).filter(
            WellnessGoal.user_id == user_id,
            WellnessGoal.goal_type == goal_type,
            WellnessGoal.is_active == True,
        ).all()
        for g in existing:
            g.is_active = False

        goal = WellnessGoal(
            user_id=user_id,
            goal_type=goal_type,
            target_value=target_value,
            unit=unit,
            start_date=start_date,
            end_date=end_date,
            is_active=True,
        )
        self.db.add(goal)
        self.db.commit()
        self.db.refresh(goal)
        logger.info(
            "Created goal: %s = %s %s for user %s",
            goal_type, target_value, unit, user_id,
        )
        return goal

    def get_active_goals(self, user_id: str) -> list[WellnessGoal]:
        """Get all active goals for a user."""
        return (
            self.db.query(WellnessGoal)
            .filter(
                WellnessGoal.user_id == user_id,
                WellnessGoal.is_active == True,
            )
            .order_by(WellnessGoal.goal_type)
            .all()
        )

    def get_all_goals(self, user_id: str) -> list[WellnessGoal]:
        """Get all goals (active and inactive) for a user."""
        return (
            self.db.query(WellnessGoal)
            .filter(WellnessGoal.user_id == user_id)
            .order_by(WellnessGoal.created_at.desc())
            .all()
        )

    def deactivate_goal(self, goal_id: str) -> bool:
        """Deactivate a goal by ID."""
        goal = self.db.query(WellnessGoal).filter(
            WellnessGoal.id == goal_id
        ).first()
        if not goal:
            return False
        goal.is_active = False
        self.db.commit()
        return True

    # ------------------------------------------------ Goal Progress
    def get_goal_progress(
        self, user_id: str, date_str: str | None = None
    ) -> list[dict]:
        """Get progress for all active goals on a given date."""
        if not date_str:
            date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        goals = self.get_active_goals(user_id)
        if not goals:
            return []

        metric = self.db.query(HealthMetric).filter(
            HealthMetric.user_id == user_id,
            HealthMetric.date == date_str,
        ).order_by(HealthMetric.created_at.desc()).first()

        results = []
        for goal in goals:
            current_value = self._get_metric_value(goal.goal_type, metric)
            target = goal.target_value
            if target > 0:
                # For calories, progress is inverted (lower is better)
                if goal.goal_type == "calories":
                    if current_value == 0:
                        pct = 0.0
                    elif current_value <= target:
                        pct = 100.0
                    else:
                        pct = max(0.0, 100.0 - ((current_value - target) / target * 100.0))
                else:
                    pct = min(100.0, (current_value / target) * 100.0)
            else:
                pct = 0.0

            is_met = self._check_goal_met(goal.goal_type, current_value, target)

            results.append({
                "goal_id": goal.id,
                "goal_type": goal.goal_type,
                "target_value": target,
                "current_value": current_value,
                "unit": goal.unit,
                "progress_pct": round(pct, 1),
                "is_met": is_met,
                "date": date_str,
            })

        return results

    def _check_goal_met(
        self, goal_type: str, current: float, target: float
    ) -> bool:
        """Check if a goal is met for the given metric values."""
        if goal_type == "calories":
            return 0 < current <= target
        return current >= target

    def _get_metric_value(
        self, goal_type: str, metric: Optional[HealthMetric]
    ) -> float:
        """Extract the relevant metric value for a goal type."""
        if not metric:
            return 0.0
        mapping = {
            "steps": metric.steps or 0,
            "water": metric.water_glasses or 0,
            "water_glasses": metric.water_glasses or 0,
            "sleep": metric.sleep_hours or 0.0,
            "sleep_hours": metric.sleep_hours or 0.0,
            "calories": metric.calories or 0,
            "exercise": metric.exercise_minutes or 0,
            "exercise_minutes": metric.exercise_minutes or 0,
        }
        return float(mapping.get(goal_type, 0.0))

    # --------------------------------------------------- Streaks
    def calculate_streak(
        self, user_id: str, goal_type: str
    ) -> dict:
        """Calculate current and longest streak for a specific goal type.

        A streak is the number of consecutive days the goal was met,
        counting backward from today (or the most recent logged day).
        """
        goal = self.db.query(WellnessGoal).filter(
            WellnessGoal.user_id == user_id,
            WellnessGoal.goal_type == goal_type,
            WellnessGoal.is_active == True,
        ).first()

        if not goal:
            return {
                "goal_type": goal_type,
                "current_streak": 0,
                "longest_streak": 0,
                "target_value": 0,
            }

        # Get all metrics for the user, ordered by date descending
        metrics = (
            self.db.query(HealthMetric)
            .filter(HealthMetric.user_id == user_id)
            .order_by(HealthMetric.date.desc())
            .limit(config.MAX_STREAK_DISPLAY)
            .all()
        )

        if not metrics:
            return {
                "goal_type": goal_type,
                "current_streak": 0,
                "longest_streak": 0,
                "target_value": goal.target_value,
            }

        # Build a set of dates where the goal was met
        met_dates = set()
        for m in metrics:
            value = self._get_metric_value(goal_type, m)
            if self._check_goal_met(goal_type, value, goal.target_value):
                met_dates.add(m.date)

        # Calculate current streak (consecutive days from today backward)
        today = datetime.now(timezone.utc).date()
        current_streak = 0
        check_date = today
        for _ in range(config.MAX_STREAK_DISPLAY):
            date_str = check_date.strftime("%Y-%m-%d")
            if date_str in met_dates:
                current_streak += 1
                check_date -= timedelta(days=1)
            else:
                break

        # Calculate longest streak
        if not met_dates:
            longest_streak = 0
        else:
            sorted_dates = sorted(met_dates)
            longest_streak = 1
            current_run = 1
            for i in range(1, len(sorted_dates)):
                prev = datetime.strptime(sorted_dates[i - 1], "%Y-%m-%d").date()
                curr = datetime.strptime(sorted_dates[i], "%Y-%m-%d").date()
                if (curr - prev).days == 1:
                    current_run += 1
                    longest_streak = max(longest_streak, current_run)
                else:
                    current_run = 1

        return {
            "goal_type": goal_type,
            "current_streak": current_streak,
            "longest_streak": longest_streak,
            "target_value": goal.target_value,
        }

    def get_all_streaks(self, user_id: str) -> list[dict]:
        """Get streak data for all active goals."""
        goals = self.get_active_goals(user_id)
        streaks = []
        for goal in goals:
            streak = self.calculate_streak(user_id, goal.goal_type)
            streaks.append(streak)
        return streaks

    # ----------------------------------------------- Weekly / Monthly
    def get_weekly_summary(self, user_id: str) -> dict:
        """Get a summary of goal achievement over the past 7 days."""
        return self._get_period_summary(user_id, 7)

    def get_monthly_summary(self, user_id: str) -> dict:
        """Get a summary of goal achievement over the past 30 days."""
        return self._get_period_summary(user_id, 30)

    def _get_period_summary(self, user_id: str, days: int) -> dict:
        """Calculate goal achievement summary over a period."""
        goals = self.get_active_goals(user_id)
        if not goals:
            return {
                "period_days": days,
                "goals": [],
                "overall_achievement_pct": 0.0,
            }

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

        goal_summaries = []
        total_met = 0
        total_possible = 0

        for goal in goals:
            days_met = 0
            for m in metrics:
                value = self._get_metric_value(goal.goal_type, m)
                if self._check_goal_met(goal.goal_type, value, goal.target_value):
                    days_met += 1

            total_days = len(metrics)
            pct = round((days_met / total_days * 100.0) if total_days > 0 else 0.0, 1)

            goal_summaries.append({
                "goal_type": goal.goal_type,
                "target_value": goal.target_value,
                "unit": goal.unit,
                "days_met": days_met,
                "total_days": total_days,
                "achievement_pct": pct,
            })

            total_met += days_met
            total_possible += total_days

        overall_pct = round(
            (total_met / total_possible * 100.0) if total_possible > 0 else 0.0, 1
        )

        return {
            "period_days": days,
            "goals": goal_summaries,
            "overall_achievement_pct": overall_pct,
            "total_days_tracked": len(metrics),
        }

    # ---------------------------------------- Helpers
    @staticmethod
    def _default_unit(goal_type: str) -> str:
        """Return the default unit for a goal type."""
        units = {
            "steps": "steps",
            "water": "glasses",
            "water_glasses": "glasses",
            "sleep": "hours",
            "sleep_hours": "hours",
            "calories": "kcal",
            "exercise": "minutes",
            "exercise_minutes": "minutes",
        }
        return units.get(goal_type, "units")
