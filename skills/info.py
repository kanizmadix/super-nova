"""Information lookups."""
import datetime


def get_time():
    return datetime.datetime.now().strftime("%H:%M")
