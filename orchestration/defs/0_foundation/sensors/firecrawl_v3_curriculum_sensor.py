"""
Re-export shim for firecrawl_v3_curriculum_sensor.
"""
from orchestration.defs.sensors.firecrawl_v3_curriculum_sensor import (
    CURRICULUM_MONITOR_TARGETS,
    firecrawl_v3_curriculum_sensor,
)

__all__ = ["firecrawl_v3_curriculum_sensor", "CURRICULUM_MONITOR_TARGETS"]
