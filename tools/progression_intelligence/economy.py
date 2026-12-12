"""Evidence-labelled progression pacing simulator.

This tool performs transparent arithmetic on creator-supplied assumptions. It does
not infer Roblox retention, player behavior, revenue, or recommendation ranking.
"""
from __future__ import annotations

import math
from typing import Any


class ConfigError(ValueError):
    """Raised when a progression simulation configuration is invalid."""


def _number(value: Any, field: str, *, minimum: float = 0.0, strict: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{field} must be a number.")
    result = float(value)
    if not math.isfinite(result):
        raise ConfigError(f"{field} must be finite.")
    if strict and result <= minimum:
        raise ConfigError(f"{field} must be greater than {minimum}.")
    if not strict and result < minimum:
        raise ConfigError(f"{field} must be at least {minimum}.")
    return result


def validate_config(config: Any) -> dict[str, Any]:
    """Validate and return a normalized progression-economy configuration."""
    if not isinstance(config, dict):
        raise ConfigError("The top-level JSON value must be an object.")
    if config.get("schema_version") != "1.0":
        raise ConfigError("schema_version must be '1.0'.")
    for field in ("game_name", "currency_name"):
        if not isinstance(config.get(field), str) or not config[field].strip():
            raise ConfigError(f"{field} must be a non-empty string.")

    evidence = config.get("evidence")
    if not isinstance(evidence, dict):
        raise ConfigError("evidence must be an object describing where assumptions came from.")
    if evidence.get("type") not in {"OBSERVATION", "HYPOTHESIS"}:
        raise ConfigError("evidence.type must be OBSERVATION or HYPOTHESIS.")
    if not isinstance(evidence.get("description"), str) or not evidence["description"].strip():
        raise ConfigError("evidence.description must explain the source or assumptions.")

    scenarios = config.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ConfigError("scenarios must be a non-empty array.")
    scenario_names: set[str] = set()
    normalized_scenarios = []
    for index, item in enumerate(scenarios):
        prefix = f"scenarios[{index}]"
        if not isinstance(item, dict):
            raise ConfigError(f"{prefix} must be an object.")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ConfigError(f"{prefix}.name must be a non-empty string.")
        if name in scenario_names:
            raise ConfigError(f"Scenario names must be unique: {name}.")
        scenario_names.add(name)
        normalized_scenarios.append({
            "name": name,
            "currency_earned_per_hour": _number(item.get("currency_earned_per_hour"), f"{prefix}.currency_earned_per_hour"),
            "recurring_currency_spent_per_hour": _number(item.get("recurring_currency_spent_per_hour", 0), f"{prefix}.recurring_currency_spent_per_hour"),
            "average_session_minutes": _number(item.get("average_session_minutes"), f"{prefix}.average_session_minutes", strict=True),
            "sessions_per_week": _number(item.get("sessions_per_week"), f"{prefix}.sessions_per_week", strict=True),
        })

    milestones = config.get("milestones")
    if not isinstance(milestones, list) or not milestones:
        raise ConfigError("milestones must be a non-empty array.")
    ids: set[tuple[str, str]] = set()
    normalized_milestones = []
    for index, item in enumerate(milestones):
        prefix = f"milestones[{index}]"
        if not isinstance(item, dict):
            raise ConfigError(f"{prefix} must be an object.")
        milestone_id, name, track = item.get("id"), item.get("name"), item.get("track", "main")
        if not isinstance(milestone_id, str) or not milestone_id.strip():
            raise ConfigError(f"{prefix}.id must be a non-empty string.")
        if not isinstance(name, str) or not name.strip():
            raise ConfigError(f"{prefix}.name must be a non-empty string.")
        if not isinstance(track, str) or not track.strip():
            raise ConfigError(f"{prefix}.track must be a non-empty string.")
        identity = (track, milestone_id)
        if identity in ids:
            raise ConfigError(f"Duplicate milestone id in track {track}: {milestone_id}.")
        ids.add(identity)
        normalized_milestones.append({
            "id": milestone_id, "name": name, "track": track,
            "cost": _number(item.get("cost"), f"{prefix}.cost"),
            "note": item.get("note", ""),
        })

    guardrails = config.get("guardrails", {})
    if not isinstance(guardrails, dict):
        raise ConfigError("guardrails must be an object.")
    normalized_guardrails: dict[str, float] = {}
    if "first_milestone_max_sessions" in guardrails:
        normalized_guardrails["first_milestone_max_sessions"] = _number(
            guardrails["first_milestone_max_sessions"], "guardrails.first_milestone_max_sessions", strict=True
        )
    if "max_stage_time_multiple" in guardrails:
        normalized_guardrails["max_stage_time_multiple"] = _number(
            guardrails["max_stage_time_multiple"], "guardrails.max_stage_time_multiple", minimum=1.0, strict=True
        )

    return {
        "schema_version": "1.0",
        "game_name": config["game_name"].strip(),
        "currency_name": config["currency_name"].strip(),
        "evidence": {"type": evidence["type"], "description": evidence["description"].strip()},
        "scenarios": normalized_scenarios,
        "milestones": normalized_milestones,
        "guardrails": normalized_guardrails,
    }


def simulate_progression(config: Any) -> dict[str, Any]:
    """Calculate milestone pacing under each stated player-economy scenario.

    Tracks are ordered purchase paths. Earnings and recurring sinks are average
    hourly rates supplied by the user. The result is a planning model, not a prediction.
    """
    data = validate_config(config)
    tracks: dict[str, list[dict[str, Any]]] = {}
    for milestone in data["milestones"]:
        tracks.setdefault(milestone["track"], []).append(milestone)

    reports = []
    for scenario in data["scenarios"]:
        earned = scenario["currency_earned_per_hour"]
        recurring_spend = scenario["recurring_currency_spent_per_hour"]
        net_rate = earned - recurring_spend
        session_hours = scenario["average_session_minutes"] / 60.0
        weekly_play_hours = session_hours * scenario["sessions_per_week"]
        scenario_report = {
            "name": scenario["name"],
            "currency_earned_per_hour": earned,
            "recurring_currency_spent_per_hour": recurring_spend,
            "net_currency_per_hour_before_milestone_purchases": net_rate,
            "average_session_minutes": scenario["average_session_minutes"],
            "sessions_per_week": scenario["sessions_per_week"],
            "tracks": [],
            "flags": [],
        }
        if net_rate <= 0 and any(m["cost"] > 0 for m in data["milestones"]):
            scenario_report["flags"].append({
                "code": "NON_POSITIVE_NET_CURRENCY_RATE",
                "severity": "critical",
                "message": "Recurring currency spending equals or exceeds earnings; positive-cost milestones cannot be reached under these assumptions.",
            })

        for track_name, milestones in tracks.items():
            cumulative_cost = 0.0
            previous_incremental_hours: float | None = None
            milestone_reports = []
            for milestone in milestones:
                cost = milestone["cost"]
                cumulative_cost += cost
                if net_rate > 0:
                    incremental_hours = cost / net_rate
                    cumulative_hours = cumulative_cost / net_rate
                    incremental_sessions = incremental_hours / session_hours
                    cumulative_sessions = cumulative_hours / session_hours
                    cumulative_weeks = cumulative_hours / weekly_play_hours if weekly_play_hours > 0 else None
                elif cost == 0 and cumulative_cost == 0:
                    incremental_hours = cumulative_hours = 0.0
                    incremental_sessions = cumulative_sessions = 0.0
                    cumulative_weeks = 0.0
                else:
                    incremental_hours = cumulative_hours = None
                    incremental_sessions = cumulative_sessions = None
                    cumulative_weeks = None

                flags = []
                if (
                    len(milestone_reports) == 0 and cumulative_sessions is not None
                    and "first_milestone_max_sessions" in data["guardrails"]
                    and cumulative_sessions > data["guardrails"]["first_milestone_max_sessions"]
                ):
                    flags.append({
                        "code": "FIRST_GOAL_EXCEEDS_SESSION_GUARDRAIL",
                        "severity": "review",
                        "message": "The first milestone exceeds the configured session-count guardrail.",
                    })
                max_multiple = data["guardrails"].get("max_stage_time_multiple")
                if (
                    max_multiple is not None and incremental_hours is not None
                    and previous_incremental_hours is not None
                    and incremental_hours > 0 and previous_incremental_hours > 0
                ):
                    ratio = max(incremental_hours / previous_incremental_hours, previous_incremental_hours / incremental_hours)
                    if ratio > max_multiple:
                        flags.append({
                            "code": "STAGE_PACING_DISCONTINUITY",
                            "severity": "review",
                            "message": f"This milestone's incremental earning time differs from the previous milestone by a factor of {ratio:.2f}, exceeding the configured review threshold of {max_multiple:.2f}.",
                        })
                if incremental_hours is not None and incremental_hours > 0:
                    previous_incremental_hours = incremental_hours
                if incremental_hours is None and cost > 0:
                    flags.append({
                        "code": "MILESTONE_UNREACHABLE",
                        "severity": "critical",
                        "message": "This milestone cannot be reached under the supplied net earning assumptions.",
                    })

                milestone_reports.append({
                    "id": milestone["id"], "name": milestone["name"], "cost": cost,
                    "incremental_hours_to_earn": incremental_hours,
                    "cumulative_hours_to_reach": cumulative_hours,
                    "incremental_sessions_to_earn": incremental_sessions,
                    "cumulative_sessions_to_reach": cumulative_sessions,
                    "cumulative_active_weeks_to_reach": cumulative_weeks,
                    "flags": flags,
                })
            scenario_report["tracks"].append({
                "name": track_name, "total_path_cost": cumulative_cost,
                "milestones": milestone_reports,
            })
        reports.append(scenario_report)

    return {
        "schema_version": "1.0",
        "report_type": "roblox_progression_economy_simulation",
        "game_name": data["game_name"],
        "currency_name": data["currency_name"],
        "evidence": data["evidence"],
        "assumptions_notice": (
            "Calculations use only the supplied assumptions and ordered milestone costs. "
            "They do not predict actual retention, player motivation, session behavior, revenue, "
            "Roblox discovery, or causal outcomes. Validate rates with real game data and playtests."
        ),
        "scenarios": reports,
    }
