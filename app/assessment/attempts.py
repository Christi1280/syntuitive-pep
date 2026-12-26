"""The state of one attempt while a request holds it. app.platform.storage persists it."""
from dataclasses import dataclass, field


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
