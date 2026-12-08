"""Canonical BIEP v3 AutomationCondition & Tier-Gated Schedule Helpers for Dagster 1.13+."""
from __future__ import annotations

import dagster as dg

TIER1_ACTIVE_SUBNATIONS = ("ie", "eng", "ni", "sct")
TIER2_PAUSED_SUBNATIONS = ("wls", "im", "je", "gg")


def biep_eager_or_cron_condition(cron_schedule: str = "0 4 * * *") -> dg.AutomationCondition:
    return dg.AutomationCondition.on_cron(cron_schedule) | dg.AutomationCondition.eager()


def default_schedule_status_for_subnation(slug: str) -> dg.DefaultScheduleStatus:
    return (
        dg.DefaultScheduleStatus.RUNNING
        if slug in TIER1_ACTIVE_SUBNATIONS
        else dg.DefaultScheduleStatus.STOPPED
    )


def make_eager_automation(*args: object, **kwargs: object) -> dg.AutomationCondition:
    return dg.AutomationCondition.eager()


def make_nightly_audit_automation(cron: str = "0 2 * * *", *args: object, **kwargs: object) -> dg.AutomationCondition:
    return biep_eager_or_cron_condition(cron)


def make_weekly_smoke_test_automation(cron: str = "0 3 * * 0", *args: object, **kwargs: object) -> dg.AutomationCondition:
    return biep_eager_or_cron_condition(cron)


def make_monthly_circulars_automation(cron: str = "0 4 1 * *", *args: object, **kwargs: object) -> dg.AutomationCondition:
    return biep_eager_or_cron_condition(cron)


def make_yearly_education_automation(cron: str = "0 5 1 9 *", *args: object, **kwargs: object) -> dg.AutomationCondition:
    return biep_eager_or_cron_condition(cron)


def make_ireland_lc_yearly_automation(*args: object, **kwargs: object) -> dg.AutomationCondition:
    return make_yearly_education_automation("0 5 15 8 *")


def make_ireland_jc_yearly_automation(*args: object, **kwargs: object) -> dg.AutomationCondition:
    return make_yearly_education_automation("15 5 15 8 *")


def make_england_gcse_yearly_automation(*args: object, **kwargs: object) -> dg.AutomationCondition:
    return make_yearly_education_automation("30 5 20 8 *")


def make_england_a_level_yearly_automation(*args: object, **kwargs: object) -> dg.AutomationCondition:
    return make_yearly_education_automation("45 5 15 8 *")


BIEP_DAILY_AUTOMATION = biep_eager_or_cron_condition("0 4 * * *")
BIEP_WEEKLY_AUTOMATION = biep_eager_or_cron_condition("0 3 * * 1")

__all__ = [
    "BIEP_DAILY_AUTOMATION",
    "BIEP_WEEKLY_AUTOMATION",
    "TIER1_ACTIVE_SUBNATIONS",
    "TIER2_PAUSED_SUBNATIONS",
    "biep_eager_or_cron_condition",
    "default_schedule_status_for_subnation",
    "make_eager_automation",
    "make_england_a_level_yearly_automation",
    "make_england_gcse_yearly_automation",
    "make_ireland_jc_yearly_automation",
    "make_ireland_lc_yearly_automation",
    "make_monthly_circulars_automation",
    "make_nightly_audit_automation",
    "make_weekly_smoke_test_automation",
    "make_yearly_education_automation",
]
