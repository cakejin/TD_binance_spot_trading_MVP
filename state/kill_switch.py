from __future__ import annotations

from state.enums import SystemEventType


class KillSwitch:
    def __init__(self, system_event_repository) -> None:
        self._system_event_repository = system_event_repository
        self._blocked = False
        self._consecutive_failures = 0
        self._max_consecutive_failures = 3

    def configure(self, max_consecutive_failures: int) -> None:
        self._max_consecutive_failures = max_consecutive_failures

    def is_blocked(self) -> bool:
        return self._blocked

    def record_success(self) -> None:
        self._consecutive_failures = 0

    def record_failure(self, reason: str) -> None:
        self._consecutive_failures += 1
        self._system_event_repository.insert_event(
            level="ERROR",
            event_type=SystemEventType.LOOP_FAILURE.value,
            message=reason,
        )
        if self._consecutive_failures >= self._max_consecutive_failures:
            self.trip(reason)

    def trip(self, reason: str) -> None:
        self._blocked = True
        self._system_event_repository.insert_event(
            level="CRITICAL",
            event_type=SystemEventType.KILL_SWITCH.value,
            message=reason,
        )
