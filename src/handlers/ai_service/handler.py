"""AI analysis queue consumer.

Each message on the analysis queue is a JSON object whose `type` names one piece
of AI work, such as parsing a CV or scoring an application. `TASKS` maps each
type to the function that does it. The work itself arrives with SCRUM-24 and
SCRUM-25; until then the table is empty.

A message that raises, or whose type nothing handles, is reported back as a
batch item failure. SQS tries it again, and after the third attempt moves it to
the dead letter queue, where the stack's alarm notices it. A message is never
dropped silently.
"""
import json
import logging
from typing import Any, Callable, Dict, List

logger = logging.getLogger()
logger.setLevel(logging.INFO)

Task = Callable[[Dict[str, Any]], None]

TASKS: Dict[str, Task] = {}


class UnknownTaskError(Exception):
    """A message named a type that no task handles."""


def run_message(body: Dict[str, Any]) -> None:
    task_type = body.get("type")
    task = TASKS.get(str(task_type))
    if task is None:
        raise UnknownTaskError(f"no AI task handles type {task_type!r}")
    task(body)


def lambda_handler(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    failures: List[Dict[str, str]] = []
    for record in event.get("Records", []):
        message_id = record.get("messageId", "")
        try:
            body = json.loads(record.get("body") or "{}")
            if not isinstance(body, dict):
                raise ValueError("an analysis message must be a JSON object")
            run_message(body)
        except Exception:  # noqa: BLE001
            logger.exception("analysis message %s failed", message_id)
            failures.append({"itemIdentifier": message_id})
    return {"batchItemFailures": failures}
