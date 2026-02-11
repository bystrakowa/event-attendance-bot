# Event Attendance Tracker Bot

## Purpose

Automatically tracks event registrations and calculates attendance metrics for Solopreneurs Lab events across multiple locations. Runs at 19:00 CET on event days to collect registration data from Meetup.com groups and website signups, then posts formatted reports to Fibery.

## Behavior

### Scheduling
- Checks Google Calendar daily for events
- Executes at 19:00 CET only on days with scheduled events
- Processes all events scheduled for that day

### Data Collection

**Website Registrations:**
- Reads Google Sheet: `1_vyl-ka59rbHU-RM2RWaE0Ob1xa_JanovwfcgdXLCF0`
- Counts rows where "preferred date" column matches event date
- Handles date formats: "Dec-3", "Jan-7", "2025-12-17"

**Meetup.com Registrations:**
- Checks 6 Meetup groups for events on the target date:
  - Bangalore: `https://www.meetup.com/solopreneurs-lab-bangalore/`
  - Berlin: `https://www.meetup.com/solopreneurs-lab-berlin/`
  - Belgium: `https://www.meetup.com/solopreneurs-lab-belgium/`
  - Poland: `https://www.meetup.com/solopreneurs-lab-poland/`
  - Netherlands: `https://www.meetup.com/solopreneurs-lab-netherlands/`
  - Zurich: `https://www.meetup.com/solopreneurs-lab-zurich/`
- Extracts "Going" count from each event page
- Records location name for each count

### Calculations

- **Total registrations** = Website count + sum of all Meetup "Going" counts
- **Expected attendees** = 20% of total registrations (rounded)
- **Actual attendees** = Left blank for manual entry by user

### Output Format

```
Total registrations = N (website) + N (Bangalore) + N (Berlin) + N (Belgium) + N (Poland) + N (Netherlands) + N (Zurich)
Expected attendees: N (20% of total registrations)
Actual attendees: 
```

### Fibery Integration

- Posts report to Fibery Events Calendar: `https://refact.fibery.io/Community/Events-Calendar-900`
- Creates new calendar entry if none exists for the event date
- Updates existing entry if found
- Inserts formatted report into the event cell body

## Configuration

### Environment Variables

- `FIBERY_API_TOKEN` - API token for Fibery workspace (refact.fibery.io)
- `GOOGLE_CALENDAR_ID` - Calendar ID: `c_76540dc287a40a9d6d19888566ca7e04e027278cd4e1025e132771eee0169647@group.calendar.google.com`
- `GOOGLE_API_KEY` or service account credentials for Google Calendar and Sheets API access

### External Services

**Google Calendar:**
- Used to determine event dates
- Requires read access to public calendar or API credentials

**Google Sheets:**
- Sheet ID: `1_vyl-ka59rbHU-RM2RWaE0Ob1xa_JanovwfcgdXLCF0`
- Requires read access (currently public)
- Column C contains "preferred date"

**Meetup.com:**
- Scrapes public event pages (no API key required)
- Extracts "Going" count from event attendance data

**Fibery:**
- Workspace: `refact.fibery.io`
- Database: Events Calendar (ID: 900)
- Requires API token with write permissions

## Error Handling

- If Meetup group has no event on target date, count = 0 for that location
- If Google Sheet access fails, logs error and continues with Meetup data only
- If Fibery post fails, retries once then logs error
- All errors logged with timestamp and context

## Success Criteria

- Bot runs automatically at 19:00 CET on event days
- Correctly aggregates registration counts from all sources
- Posts formatted report to correct Fibery calendar entry
- Handles missing data gracefully (no events in some locations)
- User can manually add actual attendance count later

## Installation & Testing

### Prerequisites

1. **Google Service Account**: Create a service account with Calendar and Sheets API access
   - Go to Google Cloud Console
   - Create a new project or use existing
   - Enable Google Calendar API and Google Sheets API
   - Create a service account and download the JSON key
   - Share the calendar and sheet with the service account email

2. **Fibery API Token**: Already provided in default setup

### Install the Bot

```bash
# Install package
pip install -e /workspace

# Install to marketplace
python -m event_tracker.event_tracker_install --ws=$FLEXUS_WORKSPACE
```

### Run Tests

```bash
# Unit tests
pytest tests/test_event_tracker.py -v

# All tests should pass
```

### Run the Bot

```bash
# Start the bot
python -m event_tracker.event_tracker_bot

# Check logs
tail -f /tmp/bot.log
```

### Testing with Real APIs

The bot needs real API credentials to function. Required environment variables:

- `GOOGLE_SERVICE_ACCOUNT_JSON` - Full JSON credentials for Google APIs
- `FIBERY_API_TOKEN` - Already set to default value

To test data collection:
1. Add credentials in the bot's setup dialog in Flexus UI
2. Ask the bot: "Check today's events and collect attendance data"
3. Verify it reads Google Calendar, Sheets, and scrapes Meetup groups
4. Check that the report posts correctly to Fibery

## Known Limitations & TODOs

### Completed ✓
- [x] Bot structure and core logic
- [x] Google Calendar/Sheets integration code
- [x] Meetup.com scraping implementation
- [x] Fibery API integration
- [x] Date parsing for multiple formats
- [x] Unit tests for date parsing
- [x] All imports and basic compilation tests passing

### Pending
- [ ] **Bot Images**: Need to create marketplace images
  - event_tracker-1024x1536.webp (large picture)
  - event_tracker-256x256.webp (avatar)
  - See `event_tracker/IMAGES_NEEDED.md`

- [ ] **Real API Testing**: Test with actual credentials
  - Google Calendar API (check events for specific date)
  - Google Sheets API (read website registrations)
  - Meetup.com scraping (verify extraction works with current HTML)
  - Fibery API (create/update calendar entries)

- [ ] **Integration Testing**
  - Full end-to-end flow from calendar check to Fibery post
  - Verify scheduled execution at 19:00 CET
  - Test error handling with missing/invalid data

- [ ] **Meetup Scraping Robustness**
  - Meetup.com may change their HTML structure
  - May need to handle authentication/rate limiting
  - Consider fallback strategies if scraping fails

### Notes for Production

1. **Schedule Adjustment**: Current schedule is daily checks. May want to adjust timing based on event patterns.

2. **Meetup API**: Currently scraping HTML. If available, using Meetup's official API would be more reliable (requires API key).

3. **Error Notifications**: Consider adding kanban tasks or notifications when data collection fails.

4. **Report Format**: The output format is fixed. May want to make it customizable via setup.

5. **Historical Data**: Bot doesn't store historical reports. Consider adding MongoDB storage for trend analysis.