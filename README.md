# WellnessDashboard

**A full-stack personalized wellness dashboard with health metrics tracking, goal setting, and wellness score calculation.**

WellnessDashboard is a production-ready wellness tracking application built with
a React-style single-page application frontend and a FastAPI REST backend.
It demonstrates modern health-tech architecture including user profile management,
daily health metric logging, composite wellness score calculation, goal setting
with progress tracking, streak monitoring, and trend visualization.

---

## Architecture Overview

```
+-------------------------------------------------------+
|                    Client Browser                       |
|  +--------------------------------------------------+ |
|  |          React-style SPA (Vanilla JS)             | |
|  |  - Hash-based routing (#/, #/log, #/goals, etc.) | |
|  |  - Component rendering (renderDashboard, etc.)    | |
|  |  - Canvas-based line charts                       | |
|  |  - State management (AppState)                    | |
|  |  - Fetch API client                               | |
|  +--------------------------------------------------+ |
+--------------------------+----------------------------+
                           | HTTP / REST
+--------------------------v----------------------------+
|                    FastAPI Backend                      |
|  +--------------------------------------------------+ |
|  | routes/api.py        | routes/views.py            | |
|  | - POST /api/profiles | - GET / (SPA shell)        | |
|  | - GET  /api/profiles | - GET /health              | |
|  | - POST /api/metrics  | - GET /{path} (fallback)   | |
|  | - GET  /api/metrics  |                            | |
|  | - POST /api/goals    |                            | |
|  | - GET  /api/goals    |                            | |
|  | - GET  /api/dashboard|                            | |
|  | - GET  /api/score    |                            | |
|  | - GET  /api/trends   |                            | |
|  | - GET  /api/streaks  |                            | |
|  | - GET  /api/bmi      |                            | |
|  +----------+-----------+----------------------------+ |
|             |                                          |
|  +----------v-----------------------------------------+|
|  |              Services Layer                         ||
|  |  wellness_engine.py  | goal_tracker.py              ||
|  |  - Wellness score    | - Goal CRUD                  ||
|  |  - BMI calculation   | - Progress tracking          ||
|  |  - Sub-scores        | - Streak calculation         ||
|  |  - Trend analysis    | - Period summaries           ||
|  |  - Summaries         |                              ||
|  +----------+-----------+------------------------------+|
|             |                                          |
|  +----------v-----------------------------------------+|
|  |           SQLAlchemy ORM + SQLite                   ||
|  |  UserProfile | HealthMetric | WellnessGoal          ||
|  |  DailyLog    | WellnessScore                        ||
|  +----------------------------------------------------|+
+--------------------------------------------------------+
```

---

## Features

### Core Features

1. **User Profile Management**
   - First/last name, email, date of birth, gender
   - Height (cm) and weight (kg) for BMI calculation
   - Activity level selection (sedentary to extra active)
   - Automatic age calculation from date of birth

2. **Daily Health Metric Logging**
   - Steps count
   - Water intake (glasses)
   - Sleep duration (hours)
   - Body weight (kg)
   - Calorie intake
   - Mood rating (1-5 scale with emoji indicators)
   - Exercise duration (minutes)
   - Free-text notes

3. **BMI Calculator**
   - Automatic BMI calculation from height and weight
   - Category classification: Underweight / Normal / Overweight / Obese
   - Standalone API endpoint for quick calculations

4. **Wellness Score (0-100)**
   - Composite score from six dimensions:
     - **BMI (25%)**: How close BMI is to ideal range (18.5-24.9)
     - **Activity (20%)**: Based on daily steps and exercise minutes
     - **Sleep (20%)**: Based on sleep hours vs ideal range (7-9 hrs)
     - **Hydration (15%)**: Based on water glasses vs target
     - **Mood (10%)**: Linear scale from mood rating
     - **Goal Completion (10%)**: Percentage of active goals met
   - Visual gauge display with color coding
   - Score breakdown showing each dimension

5. **Goal Setting & Tracking**
   - Set daily targets for: steps, water, sleep, calories, exercise
   - Progress bars showing current vs target
   - Automatic goal-met detection
   - Visual progress rings on goal cards

6. **Streak Tracking**
   - Consecutive days meeting each goal
   - Current streak and longest streak tracking
   - Visual streak badges with fire emoji
   - Up to 365 days of streak history

7. **Trend Charts**
   - 7-day and 30-day line charts for each metric
   - Canvas-based rendering (no external chart libraries)
   - Metrics tracked: steps, sleep, water, mood, exercise, calories, weight

8. **Weekly & Monthly Summaries**
   - Average values for all metrics
   - Weight change tracking
   - Best performance days
   - Goal achievement percentages

9. **Dashboard**
   - Wellness score gauge with animated ring
   - Today's metrics at a glance
   - Active streaks display
   - Goal completion progress bars
   - Weekly summary statistics

---

## Tech Stack

| Component      | Technology                          |
|---------------|-------------------------------------|
| Backend       | Python 3.10+ / FastAPI              |
| Database      | SQLite via SQLAlchemy ORM           |
| Frontend      | Vanilla JavaScript SPA              |
| Styling       | Custom CSS with CSS Variables       |
| Charts        | HTML5 Canvas (no external libs)     |
| Testing       | pytest + httpx                      |
| Deployment    | Docker / Docker Compose             |
| CI/CD         | GitHub Actions                      |

---

## Project Structure

```
wellness-dashboard/
├── app.py                          # FastAPI entry point (no app.run)
├── config.py                       # Configuration and constants
├── requirements.txt                # Python dependencies
├── README.md                       # This file
├── Dockerfile                      # Container definition
├── docker-compose.yml              # Container orchestration
├── start.sh                        # Development start script
├── LICENSE                         # MIT License
├── .gitignore                      # Git ignore rules
├── .github/
│   └── workflows/
│       └── ci.yml                  # CI pipeline
├── models/
│   ├── __init__.py
│   ├── database.py                 # SQLAlchemy engine and session
│   └── schemas.py                  # ORM models (5 tables)
├── routes/
│   ├── __init__.py
│   ├── api.py                      # REST API endpoints
│   └── views.py                    # SPA frontend serving
├── services/
│   ├── __init__.py
│   ├── wellness_engine.py          # Score calculation engine
│   └── goal_tracker.py             # Goal management service
├── frontend/
│   ├── index.html                  # SPA shell
│   └── static/
│       ├── css/
│       │   └── app.css             # Stylesheet (300+ lines)
│       └── js/
│           └── app.js              # SPA application (500+ lines)
├── tests/
│   ├── conftest.py                 # Fixtures
│   ├── test_api.py                 # API tests
│   ├── test_models.py              # Model tests
│   ├── test_services.py            # Service integration tests
│   ├── test_wellness_engine.py     # Wellness engine unit tests
│   └── test_goal_tracker.py        # Goal tracker unit tests
└── seed_data/
    └── data.json                   # 30 days of demo data
```

---

## Quick Start

### Prerequisites
- Python 3.10 or higher
- pip

### Local Development

```bash
# Clone the repository
git clone <repo-url>
cd wellness-dashboard

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Start the server
uvicorn app:app --host 0.0.0.0 --port 8029 --reload
```

Open your browser to `http://localhost:8029`

### Using start.sh

```bash
chmod +x start.sh
./start.sh
```

### Using Docker

```bash
# Build and run
docker-compose up --build

# Or without compose
docker build -t wellness-dashboard .
docker run -p 8029:8029 wellness-dashboard
```

---

## API Reference

### Health Check
- `GET /api/health` - Service health status
- `GET /health` - Root health check

### User Profiles
- `POST /api/profiles` - Create a new user profile
- `GET /api/profiles` - List all profiles (search, pagination)
- `GET /api/profiles/{id}` - Get profile by ID
- `PUT /api/profiles/{id}` - Update profile

### Health Metrics
- `POST /api/metrics` - Log daily metrics (creates or updates)
- `GET /api/metrics?user_id={id}&days=30` - Get metric history
- `GET /api/metrics/{id}` - Get single metric entry

### Wellness Goals
- `POST /api/goals` - Create/update a wellness goal
- `GET /api/goals?user_id={id}` - List active goals
- `PUT /api/goals/{id}` - Update a goal
- `DELETE /api/goals/{id}` - Deactivate a goal

### Dashboard & Score
- `GET /api/dashboard/{user_id}` - Full dashboard data
- `GET /api/score/{user_id}` - Calculate wellness score
- `GET /api/score/{user_id}/history?days=30` - Score history

### Trends & Summaries
- `GET /api/trends/{user_id}?days=30` - Metric trends
- `GET /api/summary/{user_id}/weekly` - Weekly summary
- `GET /api/summary/{user_id}/monthly` - Monthly summary

### Streaks & Progress
- `GET /api/streaks/{user_id}` - All goal streaks
- `GET /api/progress/{user_id}` - Today's goal progress

### BMI Calculator
- `GET /api/bmi?height_cm=170&weight_kg=70` - Calculate BMI

---

## Wellness Score Calculation

The wellness score is a composite metric (0-100) derived from six weighted dimensions:

| Dimension        | Weight | Ideal Range           | Scoring Logic                          |
|-----------------|--------|-----------------------|----------------------------------------|
| BMI             | 25%    | 18.5 - 24.9          | 100 if in range, linear penalty outside|
| Activity        | 20%    | 8K-15K steps + 30-90 min exercise | Steps (60%) + Exercise (40%) |
| Sleep           | 20%    | 7.0 - 9.0 hours      | 100 if in range, penalty outside       |
| Hydration       | 15%    | 8 - 12 glasses        | Linear scale to target                 |
| Mood            | 10%    | 1-5 scale             | Linear: (mood-1)/4 * 100              |
| Goal Completion | 10%    | Goals met / total     | Percentage of active goals achieved    |

### Score Categories
- **80-100**: Excellent - Your wellness is on track
- **60-79**: Good - Minor improvements needed
- **40-59**: Fair - Multiple areas need attention
- **0-39**: Needs Improvement - Focus on key health habits

---

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=term-missing

# Run specific test file
pytest tests/test_wellness_engine.py -v

# Run specific test class
pytest tests/test_models.py::TestUserProfile -v
```

### Test Categories
- **test_api.py**: Profile, metric, and goal CRUD operations
- **test_models.py**: ORM model creation, serialization, BMI calculation
- **test_services.py**: Integration tests for WellnessEngine and GoalTracker
- **test_wellness_engine.py**: Unit tests for all scoring functions
- **test_goal_tracker.py**: Unit tests for goal management and streaks

---

## Configuration

Key configuration values in `config.py`:

| Variable              | Default    | Description                    |
|----------------------|------------|--------------------------------|
| `WELLNESS_PORT`      | 8029     | Server port                    |
| `WELLNESS_DEBUG`     | false      | Debug mode                     |
| `DATABASE_URL`       | SQLite     | Database connection string     |
| `WELLNESS_SCORE_WEIGHTS` | See above | Score dimension weights    |
| `DEFAULT_TARGETS`    | Various    | Default daily goal targets     |
| `IDEAL_RANGES`       | Various    | Ideal ranges for scoring       |

---

## Seed Data

The project includes 30 days of sample data for a demo user ("Alex Demo")
with realistic daily metrics including steps, water intake, sleep hours,
calories, mood ratings, exercise minutes, and weight tracking.

To reset the database and reload seed data:

```bash
rm -rf instance/
uvicorn app:app --host 0.0.0.0 --port 8029
```

---

## SPA Frontend Views

| Route       | View         | Description                              |
|------------|--------------|------------------------------------------|
| `#/`       | Dashboard    | Wellness score gauge, today's metrics, streaks, goals |
| `#/log`    | Log Metrics  | Daily entry form with mood selector      |
| `#/goals`  | Goals        | Goal cards with progress bars & streaks  |
| `#/trends` | Trends       | 7-day and 30-day line charts             |
| `#/profile`| Profile      | Personal info and BMI display            |

---

## License

MIT License. See [LICENSE](LICENSE) for details.
