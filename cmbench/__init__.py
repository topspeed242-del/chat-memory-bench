"""Chat Memory Bench: does a chat's memory bring back what a long agent chat said earlier?"""

BENCH_VERSION = "1.0"  # raise on any change to the chats, the questions or the scoring (constitution II)
SEED = 2026
BUDGET = {"passages": 5, "chars": 6000}  # what is checked of a lookup's answer, the same for every system
SIZES = ("small", "large", "xl")
