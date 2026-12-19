"""The school's own settings, in one place. Plain Python, so the scheduling engine can use them."""

from datetime import timedelta

PICKUP_BUFFER = timedelta(minutes=15)
