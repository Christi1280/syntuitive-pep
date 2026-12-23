"""Bounded, server-side guest attempts. Swap this store for persistent storage later."""
from contextlib import contextmanager
from dataclasses import dataclass, field
from secrets import token_urlsafe
from threading import RLock
from time import time


@dataclass
class Attempt:
    owner: str
    paper_id: str
    started: float
    deadline: float | None
    responses: dict = field(default_factory=dict)
    completed: float | None = None
    expired: bool = False
    flags: set[str] = field(default_factory=set)
    question_id: str | None = None
    generation: int = 0
    revisions: dict[str, int] = field(default_factory=dict)

    def expire(self, now):
        if self.completed is None and self.deadline is not None and now >= self.deadline:
            self.completed = self.deadline
            self.expired = True


class AttemptStore:
    def __init__(self, clock=time, capacity=256, ttl=86400):
        self.clock = clock
        self.capacity = capacity
        self.ttl = ttl
        self._items = {}
        self._lock = RLock()

    def start(self, owner, paper_id, *, timed, minutes):
        with self._lock:
            now = self.clock()
            self._purge(now)
            if len(self._items) >= self.capacity:
                return None
            token = token_urlsafe(24)
            self._items[token] = Attempt(owner, paper_id, now, now + 60 * minutes if timed else None)
            return token

    def _purge(self, now):
        for token in list(self._items):
            if now - self._items[token].started >= self.ttl:
                del self._items[token]

    @contextmanager
    def access(self, token, owner):
        with self._lock:
            now = self.clock()
            self._purge(now)
            attempt = self._items.get(token)
            if attempt is not None and attempt.owner == owner:
                attempt.expire(now)
                yield attempt, now
            else:
                yield None, now
