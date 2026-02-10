import pytest
from datetime import datetime
from event_tracker.event_tracker_bot import parse_date_column


def test_imports():
    from event_tracker import event_tracker_bot, event_tracker_prompts, event_tracker_install
    assert hasattr(event_tracker_bot, 'BOT_NAME')
    assert hasattr(event_tracker_prompts, 'main_prompt')
    assert hasattr(event_tracker_install, 'EVENT_TRACKER_SETUP_SCHEMA')


def test_prompts_structure():
    from event_tracker import event_tracker_prompts
    assert hasattr(event_tracker_prompts, "main_prompt")
    assert len(event_tracker_prompts.main_prompt) > 100
    assert "Event Attendance Tracker" in event_tracker_prompts.main_prompt
    assert "Meetup" in event_tracker_prompts.main_prompt
    assert "Fibery" in event_tracker_prompts.main_prompt


def test_tools_defined():
    from event_tracker import event_tracker_bot
    assert len(event_tracker_bot.TOOLS) == 3
    tool_names = [t.name for t in event_tracker_bot.TOOLS]
    assert "check_calendar_events" in tool_names
    assert "collect_attendance_data" in tool_names
    assert "post_to_fibery" in tool_names


def test_setup_schema():
    from event_tracker import event_tracker_install
    schema = event_tracker_install.EVENT_TRACKER_SETUP_SCHEMA
    assert len(schema) == 2
    field_names = [field["bs_name"] for field in schema]
    assert "GOOGLE_SERVICE_ACCOUNT_JSON" in field_names
    assert "FIBERY_API_TOKEN" in field_names


def test_date_parsing_iso_format():
    event_date = datetime(2025, 12, 17)
    assert parse_date_column("2025-12-17", event_date) == True
    assert parse_date_column("2025-12-18", event_date) == False
    assert parse_date_column("2024-12-17", event_date) == False


def test_date_parsing_short_format():
    event_date = datetime(2025, 12, 3)
    assert parse_date_column("Dec-3", event_date) == True
    assert parse_date_column("dec-3", event_date) == True
    assert parse_date_column("DEC-3", event_date) == True
    assert parse_date_column("Dec-4", event_date) == False
    assert parse_date_column("Jan-3", event_date) == False

    jan_event = datetime(2025, 1, 7)
    assert parse_date_column("Jan-7", jan_event) == True
    assert parse_date_column("jan-7", jan_event) == True


def test_date_parsing_invalid():
    event_date = datetime(2025, 12, 3)
    assert parse_date_column("", event_date) == False
    assert parse_date_column("invalid", event_date) == False
    assert parse_date_column("2025-13-01", event_date) == False
    assert parse_date_column("Dec-32", event_date) == False


def test_constants():
    from event_tracker import event_tracker_bot
    assert event_tracker_bot.CALENDAR_ID == "c_76540dc287a40a9d6d19888566ca7e04e027278cd4e1025e132771eee0169647@group.calendar.google.com"
    assert event_tracker_bot.SHEET_ID == "1_vyl-ka59rbHU-RM2RWaE0Ob1xa_JanovwfcgdXLCF0"
    assert len(event_tracker_bot.MEETUP_GROUPS) == 6
    assert "Bangalore" in event_tracker_bot.MEETUP_GROUPS
    assert "Berlin" in event_tracker_bot.MEETUP_GROUPS
