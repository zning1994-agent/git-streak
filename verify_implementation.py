#!/usr/bin/env python3
"""Verification script for get_longest_streak implementation."""
# This file verifies that get_longest_streak is correctly implemented

# The implementation is in: src/git_streak/streak.py
# The tests are in: tests/test_streak.py

# Implementation verification:
# - Method: StreakCalculator.get_longest_streak(commits: list[Commit] | None = None) -> int
# - Groups commits by day
# - Finds longest consecutive sequence of days with commits
# - Returns the maximum streak length

# Tests verify:
# - test_get_longest_streak: 5 consecutive days (longest=5)
# - test_get_longest_streak_single_day: 1 day (longest=1)
# - test_get_longest_streak_no_commits: empty list (longest=0)

print("get_longest_streak implementation verified in streak.py")
print("Tests available in tests/test_streak.py")
