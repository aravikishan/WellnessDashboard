"""Service integration tests for WellnessDashboard."""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.wellness_engine import WellnessEngine
from services.goal_tracker import GoalTracker
from models.schemas import UserProfile, HealthMetric, WellnessGoal


class TestWellnessEngineIntegration:
    """Integration tests for WellnessEngine with database."""

    def test_compute_score_no_metrics(self, db_session, sample_user):
        """Test score computation when no metrics are logged."""
        engine = WellnessEngine(db_session)
        result = engine.compute_score_for_user("user001", "2025-01-20")
        assert result["overall_score"] == 0
        assert "message" in result

    def test_compute_score_with_metrics(self, db_session, sample_user, sample_metric):
        """Test score computation with logged metrics."""
        engine = WellnessEngine(db_session)
        result = engine.compute_score_for_user("user001", "2025-01-15")
        assert result["overall_score"] > 0
        assert "bmi_score" in result
        assert "activity_score" in result
        assert "sleep_score" in result
        assert "hydration_score" in result
        assert "mood_score" in result

    def test_compute_score_with_goals(self, db_session, sample_user, sample_metric, sample_goals):
        """Test score includes goal completion component."""
        engine = WellnessEngine(db_session)
        result = engine.compute_score_for_user("user001", "2025-01-15")
        assert "goal_score" in result
        # With 8500 steps (goal 10000), 7 water (goal 8), 7.5 sleep (goal 7) met,
        # 1900 cal (goal 2000) met => 2 out of 4 met
        assert result["goal_score"] >= 0

    def test_get_metric_trends(self, db_session, sample_user, sample_metrics_week):
        """Test trend data retrieval."""
        engine = WellnessEngine(db_session)
        trends = engine.get_metric_trends("user001", 30)
        assert "dates" in trends
        assert "steps" in trends
        assert len(trends["dates"]) == 7

    def test_get_summary(self, db_session, sample_user, sample_metrics_week):
        """Test summary computation."""
        engine = WellnessEngine(db_session)
        summary = engine.get_summary("user001", 30)
        assert summary["entries"] == 7
        assert "avg_steps" in summary
        assert "avg_sleep_hours" in summary
        assert summary["avg_steps"] > 0


class TestGoalTrackerIntegration:
    """Integration tests for GoalTracker with database."""

    def test_create_goal(self, db_session, sample_user):
        """Test creating a new goal."""
        tracker = GoalTracker(db_session)
        goal = tracker.create_goal("user001", "steps", 10000)
        assert goal.goal_type == "steps"
        assert goal.target_value == 10000
        assert goal.is_active is True

    def test_create_goal_deactivates_existing(self, db_session, sample_user, sample_goals):
        """Test that creating a new goal deactivates existing same-type goals."""
        tracker = GoalTracker(db_session)
        new_goal = tracker.create_goal("user001", "steps", 12000)

        # Old steps goal should be deactivated
        old_goal = db_session.query(WellnessGoal).filter(
            WellnessGoal.id == "goal001"
        ).first()
        assert old_goal.is_active is False
        assert new_goal.is_active is True
        assert new_goal.target_value == 12000

    def test_get_goal_progress(self, db_session, sample_user, sample_metric, sample_goals):
        """Test goal progress calculation."""
        tracker = GoalTracker(db_session)
        progress = tracker.get_goal_progress("user001", "2025-01-15")
        assert len(progress) == 4  # 4 goals

        # Find steps progress (8500 / 10000 = 85%)
        steps_p = next(p for p in progress if p["goal_type"] == "steps")
        assert steps_p["current_value"] == 8500
        assert steps_p["progress_pct"] == 85.0
        assert steps_p["is_met"] is False

    def test_goal_met_detection(self, db_session, sample_user, sample_metric, sample_goals):
        """Test goal met detection for various types."""
        tracker = GoalTracker(db_session)
        progress = tracker.get_goal_progress("user001", "2025-01-15")

        # Sleep goal: 7.5 >= 7.0 -> met
        sleep_p = next(p for p in progress if p["goal_type"] == "sleep_hours")
        assert sleep_p["is_met"] is True

        # Calories goal: 1900 <= 2000 -> met (staying under target)
        cal_p = next(p for p in progress if p["goal_type"] == "calories")
        assert cal_p["is_met"] is True

    def test_deactivate_goal(self, db_session, sample_user, sample_goals):
        """Test deactivating a goal."""
        tracker = GoalTracker(db_session)
        result = tracker.deactivate_goal("goal001")
        assert result is True

        goal = db_session.query(WellnessGoal).filter(
            WellnessGoal.id == "goal001"
        ).first()
        assert goal.is_active is False

    def test_deactivate_nonexistent_goal(self, db_session):
        """Test deactivating a goal that doesn't exist."""
        tracker = GoalTracker(db_session)
        result = tracker.deactivate_goal("nonexistent")
        assert result is False
