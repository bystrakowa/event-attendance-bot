import asyncio
import json

from flexus_client_kit import ckit_client, ckit_bot_install
from flexus_client_kit import ckit_cloudtool

from event_tracker import event_tracker_prompts


BOT_DESCRIPTION = """
## Event Attendance Tracker - Automated Registration Monitoring

Automatically tracks event registrations and attendance metrics for Solopreneurs Lab events across multiple locations.

**Key Features:**
- **Daily Calendar Check**: Monitors Google Calendar for scheduled events
- **Multi-Source Data Collection**: Aggregates registrations from website (Google Sheets) and 6 Meetup.com groups
- **Automated Reporting**: Posts formatted reports to Fibery Events Calendar at 19:00 CET
- **Smart Date Matching**: Handles multiple date formats (Dec-3, Jan-7, 2025-12-17)
- **Location Tracking**: Monitors Bangalore, Berlin, Belgium, Poland, Netherlands, and Zurich

**Data Sources:**
- Website registrations via Google Sheets
- Meetup.com groups across 6 locations
- Google Calendar for event scheduling

**Output:**
- Total registrations breakdown by source
- Expected attendees (20% of registrations)
- Formatted reports posted to Fibery

**Perfect for:**
- Event organizers tracking RSVPs
- Multi-location event management
- Automated attendance forecasting
"""

EVENT_TRACKER_SETUP_SCHEMA = [
    {
        "bs_name": "GOOGLE_SERVICE_ACCOUNT_JSON",
        "bs_type": "string_multiline",
        "bs_default": "",
        "bs_group": "Google API",
        "bs_order": 1,
        "bs_importance": 1,
        "bs_description": "Google Service Account JSON credentials for Calendar and Sheets API access",
        "bs_placeholder": '{"type": "service_account", "project_id": "...", ...}',
    },
    {
        "bs_name": "FIBERY_API_TOKEN",
        "bs_type": "string_long",
        "bs_default": "67a49f23.c7035e8a54d33878eac03c6504270743c07",
        "bs_group": "Fibery",
        "bs_order": 1,
        "bs_importance": 1,
        "bs_description": "API token for Fibery workspace (refact.fibery.io)",
    },
]


async def install(
    client: ckit_client.FlexusClient,
    ws_id: str,
    bot_name: str,
    bot_version: str,
    tools: list[ckit_cloudtool.CloudTool],
):
    bot_internal_tools = json.dumps([t.openai_style_tool() for t in tools])

    await ckit_bot_install.marketplace_upsert_dev_bot(
        client,
        ws_id=ws_id,
        marketable_name=bot_name,
        marketable_version=bot_version,
        marketable_accent_color="#4A90E2",
        marketable_title1="Event Attendance Tracker",
        marketable_title2="Automated event registration tracking across multiple locations",
        marketable_author="Solopreneurs Lab",
        marketable_occupation="Event Analytics Bot",
        marketable_description=BOT_DESCRIPTION,
        marketable_typical_group="Operations / Events",
        marketable_github_repo="https://github.com/yourusername/event-tracker-bot.git",
        marketable_run_this="python -m event_tracker.event_tracker_bot",
        marketable_setup_default=EVENT_TRACKER_SETUP_SCHEMA,
        marketable_featured_actions=[
            {
                "feat_question": "Check today's events and collect attendance data",
                "feat_expert": "default",
                "feat_depends_on_setup": ["GOOGLE_SERVICE_ACCOUNT_JSON"]
            },
            {
                "feat_question": "Show me the registration counts for today",
                "feat_expert": "default",
                "feat_depends_on_setup": ["GOOGLE_SERVICE_ACCOUNT_JSON"]
            },
        ],
        marketable_intro_message="Hello! I'm the Event Attendance Tracker. I monitor Solopreneurs Lab events across multiple locations and automatically track registrations from your website and Meetup groups. I run at 19:00 CET daily to collect data and post reports to Fibery. How can I help you today?",
        marketable_preferred_model_default="grok-4-1-fast-non-reasoning",
        marketable_daily_budget_default=50_000,
        marketable_default_inbox_default=5_000,
        marketable_experts=[
            ("default", ckit_bot_install.FMarketplaceExpertInput(
                fexp_system_prompt=event_tracker_prompts.main_prompt,
                fexp_python_kernel="",
                fexp_block_tools="",
                fexp_allow_tools="",
                fexp_app_capture_tools=bot_internal_tools,
                fexp_description="Main expert that checks calendar, collects registration data, and posts reports to Fibery.",
            )),
        ],
        marketable_tags=["Events", "Analytics", "Automation"],
        marketable_schedule=[
            {
                "sched_type": "SCHED_ANY",
                "sched_when": "EVERY:1d",
                "sched_first_question": "Check if there are any events today in the calendar. If yes, collect attendance data and post the report to Fibery.",
                "sched_fexp_name": "default",
            },
        ],
    )


if __name__ == "__main__":
    from event_tracker import event_tracker_bot
    args = ckit_bot_install.bot_install_argparse()
    client = ckit_client.FlexusClient("event_tracker_install")
    asyncio.run(install(
        client,
        ws_id=args.ws,
        bot_name=event_tracker_bot.BOT_NAME,
        bot_version=event_tracker_bot.BOT_VERSION,
        tools=event_tracker_bot.TOOLS
    ))
