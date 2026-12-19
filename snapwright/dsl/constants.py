"""Constants shared across DSL components."""

MONITOR_BUS_BY_NAME = {
    "monitor_1": 5,
    "monitor_2": 6,
    "monitor_3": 7,
    "monitor_4": 8,
}
MONITOR_BUS_NUMBERS = set(MONITOR_BUS_BY_NAME.values())
MONITOR_BUS_KEYS = [str(i) for i in sorted(MONITOR_BUS_NUMBERS)]

MIX_BUS_NUMBERS = [i for i in range(1, 17) if i not in MONITOR_BUS_NUMBERS]
MIX_BUS_KEYS = [str(i) for i in MIX_BUS_NUMBERS]
