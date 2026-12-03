# Meal planner nudges (optional)

Offer once, in one line, after the first saved plan: "Want a Saturday reminder to plan next week, and a 4 PM note with tonight's dinner?" Set up only on a yes, and only if the session has a scheduler. Look for the tools with ToolSearch before deciding none exists.

## The prompts

Saturday 10 AM, user's local time:
```
Meal planner: use the meal-planner skill to plan next week's meals from my Meal Planner
dashboard (<dashboard URL>): reuse anything left from this week, keep my saved settings,
then make the grocery list. Keep the message short.
```

Daily 4 PM (optional):
```
Meal planner tonight: use the meal-planner skill to tell me tonight's dinner from my Meal
Planner dashboard (<dashboard URL>) with its steps, and anything to thaw for tomorrow. Three lines at most.
```

The dashboard URL must be in the prompt: each scheduled run starts fresh.

## Pick a scheduler

| Environment | Tool | Notes |
|---|---|---|
| Claude Code on the web / cloud sessions | `create_trigger` (claude-code-remote) | Cron routine; each run is a new session. |
| Claude Code CLI or desktop | `CronCreate`, or the app's scheduled tasks | Runs while the app or machine is on. |
| Claude.ai / Cowork with scheduled tasks | the scheduled-task tool or Schedule button | Same prompts. |
| None | Tell the user | "Say 'plan next week' or 'what's for dinner' any time." |

Cron (local time): Saturday `7 10 * * 6`, daily `53 15 * * *`. Use an odd minute so runs don't all start on the hour. Say the times in the user's time zone; if unknown and the scheduler needs one, use UTC and say so.

Before creating, list existing jobs (`list_triggers`, `CronList`) and reuse any that already runs the meal planner. When they stop using the planner, offer to delete them.
