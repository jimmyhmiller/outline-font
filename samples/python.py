import json
from dataclasses import dataclass

MAX_RETRIES = 3


@dataclass
class Job:
    """One unit of work, waiting for a worker."""

    name: str
    priority: int
    tags: list[str]
    owner: Optional[str]

    def label(self) -> str:
        return f"{self.name} ({self.priority})"

    @property
    def urgent(self):
        return self.priority > 5


class Queue:
    def __init__(self, jobs=None):
        self.jobs = list(jobs or [])

    async def drain(self, worker):
        while self.jobs:
            job = self.jobs.pop()
            if job.urgent:
                await worker(job)
            else:
                print("skipping", job.name)


def load(path):
    with open(path) as file:
        return [Job(**row) for row in json.load(file)]


if __name__ == "__main__":
    queue = Queue(load("jobs.json"))
    print(len(queue.jobs))
