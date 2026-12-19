"""The school's own settings, in one place. Plain Python, so the scheduling engine can use them."""

from dataclasses import dataclass
from datetime import timedelta

PICKUP_BUFFER = timedelta(minutes=15)
DAY_BEFORE_HOUR = 18
EXTRA_LESSON_PAISE = 45_000
PRACTICE_PASS_MARK = 7


@dataclass(frozen=True)
class PreferencePoints:
    """What each Preference is worth when ranking free times. They add up to 100."""

    preferred_time: int = 40  # Or closeness to a time the learner asked for
    same_instructor: int = 25
    even_spacing: int = 15
    same_vehicle: int = 10
    short_travel: int = 10


PREFERENCE_POINTS = PreferencePoints()
CLOSE_TO_A_TIME = timedelta(hours=2)  # Further than this from a preferred time earns nothing
WELL_SPACED_DAYS = 3  # Further than this from the ideal date earns nothing
MOST_NEAR_MISSES = 3

REFRESHER_PRIORITY = 0.5
TIRING_RUN_DAYS = 3  # Lessons on this many days in a row lower a learner's Priority
TIRING_RUN_FACTOR = 0.5
TEST_OPENS_AFTER = timedelta(days=30)  # From the issue of a learner's licence
DRIVING_TEST_MINUTES = 60
VEHICLE_NOTICE_DAYS = 14

DRAFT_HOLD = timedelta(hours=24)
DRAFT_SEARCH_DAYS = timedelta(days=3)
RECOVERY_DAYS = timedelta(days=7)  # How far ahead a Recovery Plan may move a lesson
MOST_ALTERNATIVES = 3  # Kept for each lesson, besides the fix chosen for it
