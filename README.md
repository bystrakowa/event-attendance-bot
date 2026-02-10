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