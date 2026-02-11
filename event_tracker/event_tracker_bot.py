import asyncio
import logging
import json
import re
from datetime import datetime, time
from typing import Dict, Any, Optional, List
import pytz

import aiohttp
from bs4 import BeautifulSoup
from google.oauth2 import service_account
from googleapiclient.discovery import build

from flexus_client_kit import ckit_client
from flexus_client_kit import ckit_cloudtool
from flexus_client_kit import ckit_bot_exec
from flexus_client_kit import ckit_shutdown
from event_tracker import event_tracker_install

logger = logging.getLogger("bot_event_tracker")

BOT_NAME = "event_tracker"
BOT_VERSION = "0.1.0"

CALENDAR_ID = "c_76540dc287a40a9d6d19888566ca7e04e027278cd4e1025e132771eee0169647@group.calendar.google.com"
SHEET_ID = "1_vyl-ka59rbHU-RM2RWaE0Ob1xa_JanovwfcgdXLCF0"

MEETUP_GROUPS = {
    "Bangalore": "solopreneurs-lab-bangalore",
    "Berlin": "solopreneurs-lab-berlin",
    "Belgium": "solopreneurs-lab-belgium",
    "Poland": "solopreneurs-lab-poland",
    "Netherlands": "solopreneurs-lab-netherlands",
    "Zurich": "solopreneurs-lab-zurich",
}

CHECK_CALENDAR_TOOL = ckit_cloudtool.CloudTool(
    strict=True,
    name="check_calendar_events",
    description="Check Google Calendar for events on a specific date. Returns list of events.",
    parameters={
        "type": "object",
        "properties": {
            "date": {"type": "string", "description": "Date in YYYY-MM-DD format"},
        },
        "required": ["date"],
        "additionalProperties": False,
    },
)

COLLECT_ATTENDANCE_TOOL = ckit_cloudtool.CloudTool(
    strict=True,
    name="collect_attendance_data",
    description="Collect registration counts from Google Sheets and all Meetup groups for a specific date.",
    parameters={
        "type": "object",
        "properties": {
            "date": {"type": "string", "description": "Event date in YYYY-MM-DD format"},
        },
        "required": ["date"],
        "additionalProperties": False,
    },
)

POST_TO_FIBERY_TOOL = ckit_cloudtool.CloudTool(
    strict=True,
    name="post_to_fibery",
    description="Post formatted attendance report to Fibery Events Calendar.",
    parameters={
        "type": "object",
        "properties": {
            "date": {"type": "string", "description": "Event date in YYYY-MM-DD format"},
            "report": {"type": "string", "description": "Formatted report text"},
        },
        "required": ["date", "report"],
        "additionalProperties": False,
    },
)

TOOLS = [
    CHECK_CALENDAR_TOOL,
    COLLECT_ATTENDANCE_TOOL,
    POST_TO_FIBERY_TOOL,
]


def parse_date_column(date_str: str, event_date: datetime) -> bool:
    if not date_str:
        return False

    date_str = date_str.strip()

    if re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
        try:
            parsed = datetime.strptime(date_str, '%Y-%m-%d')
            return parsed.date() == event_date.date()
        except:
            pass

    month_day_match = re.match(r'^([A-Za-z]{3})-(\d{1,2})$', date_str)
    if month_day_match:
        month_str, day_str = month_day_match.groups()
        month_map = {
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
            'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
        }
        month_num = month_map.get(month_str.lower())
        if month_num:
            return event_date.month == month_num and event_date.day == int(day_str)

    return False


async def check_calendar_events(google_creds, date_str: str) -> List[Dict]:
    try:
        service = build('calendar', 'v3', credentials=google_creds)

        start_datetime = datetime.strptime(date_str, '%Y-%m-%d')
        end_datetime = start_datetime.replace(hour=23, minute=59, second=59)

        events_result = service.events().list(
            calendarId=CALENDAR_ID,
            timeMin=start_datetime.isoformat() + 'Z',
            timeMax=end_datetime.isoformat() + 'Z',
            singleEvents=True,
            orderBy='startTime'
        ).execute()

        events = events_result.get('items', [])
        return [{"title": e.get("summary", ""), "start": e.get("start", {}).get("dateTime", "")} for e in events]
    except Exception as e:
        logger.error(f"Error checking calendar: {e}")
        return []


async def get_sheet_registrations(google_creds, date_str: str) -> int:
    try:
        service = build('sheets', 'v4', credentials=google_creds)
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=SHEET_ID, range='Sheet1!C:C').execute()
        values = result.get('values', [])

        event_date = datetime.strptime(date_str, '%Y-%m-%d')
        count = 0
        for row in values[1:]:
            if row and parse_date_column(row[0], event_date):
                count += 1

        logger.info(f"Found {count} website registrations for {date_str}")
        return count
    except Exception as e:
        logger.error(f"Error reading Google Sheet: {e}")
        return 0


async def scrape_meetup_group(session: aiohttp.ClientSession, group_slug: str, date_str: str) -> int:
    try:
        url = f"https://www.meetup.com/{group_slug}/events/"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=30)) as response:
            if response.status != 200:
                logger.warning(f"Failed to fetch {group_slug}: status {response.status}")
                return 0

            html = await response.text()
            soup = BeautifulSoup(html, 'html.parser')

            event_date = datetime.strptime(date_str, '%Y-%m-%d').date()

            going_count = 0

            for count_elem in soup.find_all(string=re.compile(r'\d+\s+going', re.IGNORECASE)):
                match = re.search(r'(\d+)\s+going', count_elem, re.IGNORECASE)
                if match:
                    potential_count = int(match.group(1))
                    if potential_count > going_count:
                        going_count = potential_count

            logger.info(f"Found {going_count} attendees for {group_slug} on {date_str}")
            return going_count

    except asyncio.TimeoutError:
        logger.error(f"Timeout scraping {group_slug}")
        return 0
    except Exception as e:
        logger.error(f"Error scraping {group_slug}: {e}")
        return 0


async def collect_all_registrations(google_creds, date_str: str) -> Dict[str, int]:
    website_count = await get_sheet_registrations(google_creds, date_str)

    meetup_counts = {}
    async with aiohttp.ClientSession() as session:
        tasks = []
        for location, group_slug in MEETUP_GROUPS.items():
            tasks.append(scrape_meetup_group(session, group_slug, date_str))

        results = await asyncio.gather(*tasks)
        for location, count in zip(MEETUP_GROUPS.keys(), results):
            meetup_counts[location] = count

    return {
        "website": website_count,
        **meetup_counts
    }


async def post_to_fibery(fibery_token: str, date_str: str, report: str) -> str:
    try:
        headers = {
            'Authorization': f'Token {fibery_token}',
            'Content-Type': 'application/json'
        }

        base_url = 'https://refact.fibery.io/api/commands'

        query_payload = [{
            "command": "fibery.entity/query",
            "args": {
                "query": {
                    "q/from": "Community/Events Calendar",
                    "q/select": ["fibery/id", "Community/name", "Community/Event Date"],
                    "q/where": ["=", ["Community/Event Date"], f"${date_str}"]
                }
            }
        }]

        async with aiohttp.ClientSession() as session:
            async with session.post(base_url, headers=headers, json=query_payload) as response:
                if response.status == 200:
                    result = await response.json()
                    existing_events = result[0].get('result', [])

                    if existing_events:
                        event_id = existing_events[0]['fibery/id']
                        update_payload = [{
                            "command": "fibery.entity/update",
                            "args": {
                                "type": "Community/Events Calendar",
                                "entity": {
                                    "fibery/id": event_id,
                                    "Community/description": report
                                }
                            }
                        }]

                        async with session.post(base_url, headers=headers, json=update_payload) as update_response:
                            if update_response.status == 200:
                                return f"✓ Updated existing event for {date_str}"
                            else:
                                error_text = await update_response.text()
                                return f"Error updating event: {error_text}"
                    else:
                        create_payload = [{
                            "command": "fibery.entity/create",
                            "args": {
                                "type": "Community/Events Calendar",
                                "entity": {
                                    "Community/name": f"Event {date_str}",
                                    "Community/Event Date": date_str,
                                    "Community/description": report
                                }
                            }
                        }]

                        async with session.post(base_url, headers=headers, json=create_payload) as create_response:
                            if create_response.status == 200:
                                return f"✓ Created new event for {date_str}"
                            else:
                                error_text = await create_response.text()
                                return f"Error creating event: {error_text}"
                else:
                    error_text = await response.text()
                    return f"Error querying Fibery: {error_text}"

    except Exception as e:
        logger.error(f"Error posting to Fibery: {e}")
        return f"Error: {str(e)}"


async def event_tracker_main_loop(fclient: ckit_client.FlexusClient, rcx: ckit_bot_exec.RobotContext) -> None:
    setup = ckit_bot_exec.official_setup_mixing_procedure(
        event_tracker_install.EVENT_TRACKER_SETUP_SCHEMA,
        rcx.persona.persona_setup
    )

    google_creds_json = setup.get("GOOGLE_SERVICE_ACCOUNT_JSON", "")
    fibery_token = setup.get("FIBERY_API_TOKEN", "")

    google_creds = None
    if google_creds_json:
        try:
            creds_dict = json.loads(google_creds_json)
            google_creds = service_account.Credentials.from_service_account_info(
                creds_dict,
                scopes=[
                    'https://www.googleapis.com/auth/calendar.readonly',
                    'https://www.googleapis.com/auth/spreadsheets.readonly'
                ]
            )
            logger.info("Google credentials loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Google credentials: {e}")

    @rcx.on_tool_call(CHECK_CALENDAR_TOOL.name)
    async def toolcall_check_calendar(toolcall: ckit_cloudtool.FCloudtoolCall, args: Dict[str, Any]) -> str:
        if not google_creds:
            return "Error: Google credentials not configured. Please add GOOGLE_SERVICE_ACCOUNT_JSON in setup."

        date_str = args["date"]
        events = await check_calendar_events(google_creds, date_str)

        if not events:
            return f"No events found on {date_str}"

        result = f"Found {len(events)} event(s) on {date_str}:\n"
        for event in events:
            result += f"- {event['title']} at {event['start']}\n"

        return result

    @rcx.on_tool_call(COLLECT_ATTENDANCE_TOOL.name)
    async def toolcall_collect_attendance(toolcall: ckit_cloudtool.FCloudtoolCall, args: Dict[str, Any]) -> str:
        if not google_creds:
            return "Error: Google credentials not configured. Please add GOOGLE_SERVICE_ACCOUNT_JSON in setup."

        date_str = args["date"]
        logger.info(f"Collecting attendance data for {date_str}")

        counts = await collect_all_registrations(google_creds, date_str)

        website = counts["website"]
        bangalore = counts["Bangalore"]
        berlin = counts["Berlin"]
        belgium = counts["Belgium"]
        poland = counts["Poland"]
        netherlands = counts["Netherlands"]
        zurich = counts["Zurich"]

        total = website + bangalore + berlin + belgium + poland + netherlands + zurich
        expected = round(total * 0.2)

        report = f"""Total registrations = {website} (website) + {bangalore} (Bangalore) + {berlin} (Berlin) + {belgium} (Belgium) + {poland} (Poland) + {netherlands} (Netherlands) + {zurich} (Zurich)
Expected attendees: {expected} (20% of total registrations)
Actual attendees: """

        return json.dumps({
            "counts": counts,
            "total": total,
            "expected": expected,
            "report": report
        }, indent=2)

    @rcx.on_tool_call(POST_TO_FIBERY_TOOL.name)
    async def toolcall_post_to_fibery(toolcall: ckit_cloudtool.FCloudtoolCall, args: Dict[str, Any]) -> str:
        if not fibery_token:
            return "Error: Fibery token not configured. Please add FIBERY_API_TOKEN in setup."

        date_str = args["date"]
        report = args["report"]

        result = await post_to_fibery(fibery_token, date_str, report)
        return result

    try:
        while not ckit_shutdown.shutdown_event.is_set():
            await rcx.unpark_collected_events(sleep_if_no_work=10.0)

    finally:
        logger.info(f"{rcx.persona.persona_id} exit")


def main():
    scenario_fn = ckit_bot_exec.parse_bot_args()
    fclient = ckit_client.FlexusClient(
        ckit_client.bot_service_name(BOT_NAME, BOT_VERSION),
        endpoint="/v1/jailed-bot"
    )

    asyncio.run(ckit_bot_exec.run_bots_in_this_group(
        fclient,
        marketable_name=BOT_NAME,
        marketable_version_str=BOT_VERSION,
        bot_main_loop=event_tracker_main_loop,
        inprocess_tools=TOOLS,
        scenario_fn=scenario_fn,
        install_func=event_tracker_install.install,
    ))


if __name__ == "__main__":
    main()
