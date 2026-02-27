"""Unit tests for GoalTracker service."""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.goal_tracker import GoalTracker
from models.schemas import UserProfile, HealthMetric, WellnessGoal


class TestGoalCreation:
    """Tests for goal creation and management."""

    def test_create_goal_with_defaults(self, db_session, sample_user):
        """Test goal creation with default unit."""
        tracker = GoalTracker(db_session)
        goal = tracker.create_goal("user001", "steps", 10000)
        assert goal.unit == "steps"
        assert goal.is_active is True

    def test_create_goal_custom_unit(self, db_session, sample_user):
        """Test goal creation with custom unit."""
        tracker = GoalTracker(db_session)
        goal = tracker.create_goal("user001", "water_glasses", 10, unit="glasses")
        assert goal.unit == "glasses"

    def test_default_unit_mapping(self):
        """Test default unit lookup for goal types."""
        assert GoalTracker._default_unit("steps") == "steps"
        assert GoalTracker._default_unit("water_glasses") == "glasses"
        assert GoalTracker._default_unit("sleep_hours") == "hours"
        assert GoalTracker._default_unit("calories") == "kcal"
        assert GoalTracker._default_unit("exercise_minutes") == "minutes"
        assert GoalTracker._default_unit("unknown") == "units"


class TestGoalProgress:
    """Tests for goal progress tracking."""

    def test_progress_no_metrics(self, db_session, sample_user, sample_goals):
        """Test progress when no metrics are logged."""
        tracker = GoalTracker(db_session)
        progress = tracker.get_goal_progress("user001", "2025-02-01")
        for p in progress:
            assert p["current_value"] == 0.0

    def test_progress_partial_completion(self, db_session, sample_user, sample_metric, sample_goals):
        """Test progress with partially met goals."""
        tracker = GoalTracker(db_session)
        progress = tracker.get_goal_progress("user001", "2025-01-15")

        # Steps: 8500 / 10000 = 85%
        steps_p = next(p for p in progress if p["goal_type"] == "steps")
        assert steps_p["progress_pct"] == 85.0

    def test_calorie_goal_logic(self, db_session, sample_user, sample_goals):
        """Test that calorie goal uses <= comparison."""
        metric = HealthMetric(
            id="caltest", user_id="user001", date="2025-02-01",
            calories=1800,
        )
        db_session.add(metric)
        db_session.commit()

        tracker = GoalTracker(db_session)
        progress = tracker.get_goal_progress("user001", "2025-02-01")
        cal_p = next(p for p in progress if p["goal_type"] == "calories")
        assert cal_p["is_met"] is True  # 1800 <= 2000

    def test_calorie_goal_exceeded(self, db_session, sample_user, sample_goals):
        """Test that exceeding calorie goal means NOT met."""
        metric = HealthMetric(
            id="caltest2", user_id="user001", date="2025-02-02",
            calories=2500,
        )
        db_session.add(metric)
        db_session.commit()

        tracker = GoalTracker(db_session)
        progress = tracker.get_goal_progress("user001", "2025-02-02")
        cal_p = next(p for p in progress if p["goal_type"] == "calories")
        assert cal_p["is_met"] is False  # 2500 > 2000


class TestStreaks:
    """Tests for streak calculation."""

    def test_streak_no_data(self, db_session, sample_user, sample_goals):
        """Test streak calculation with no metrics."""
        tracker = GoalTracker(db_session)
        streak = tracker.calculate_streak("user001", "steps")
        assert streak["current_streak"] == 0
        assert streak["longest_streak"] == 0

    def test_streak_no_goal(self, db_session, sample_user):
        """Test streak calculation with no goal set."""
        tracker = GoalTracker(db_session)
        streak = tracker.calculate_streak("user001", "steps")
        assert streak["current_streak"] == 0
        assert streak["target_value"] == 0

    def test_get_all_streaks(self, db_session, sample_user, sample_goals):
        """Test retrieving streaks for all active goals."""
        tracker = GoalTracker(db_session)
        streaks = tracker.get_all_streaks("user001")
        assert len(streaks) == 4  # 4 active goals


class TestPeriodSummary:
    """Tests for weekly/monthly summaries."""

    def test_weekly_summary_no_goals(self, db_session, sample_user):
        """Test weekly summary when no goals are set."""
        tracker = GoalTracker(db_session)
        summary = tracker.get_weekly_summary("user001")
        assert summary["overall_achievement_pct"] == 0.0

    def test_weekly_summary_with_data(self, db_session, sample_user, sample_metrics_week, sample_goals):
        """Test weekly summary with metric data."""
        tracker = GoalTracker(db_session)
        summary = tracker._get_period_summary("user001", 30)
        assert summary["total_days_tracked"] == 7
        assert len(summary["goals"]) == 4
        assert summary["overall_achievement_pct"] >= 0.0

    def test_monthly_summary(self, db_session, sample_user, sample_metrics_week, sample_goals):
        """Test monthly summary."""
        tracker = GoalTracker(db_session)
        summary = tracker.get_monthly_summary("user001")
        assert summary["period_days"] == 30
        assert "goals" in summary
