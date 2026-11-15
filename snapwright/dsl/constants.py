"""Constants shared across DSL components."""

# Monitor buses (13-16) use PRE-fader sends; FX/submix buses (1-12) use POST.
MONITOR_BUS_NUMBERS = {13, 14, 15, 16}
MONITOR_BUS_KEYS = [str(i) for i in MONITOR_BUS_NUMBERS]

MIX_BUS_NUMBERS = [i for i in range(1, 13)]
MIX_BUS_KEYS = [str(i) for i in MIX_BUS_NUMBERS]
