"""SCRUM-23. A message the AI service keeps failing on ends in the dead letter queue."""
import json

import boto3
import pytest
from moto import mock_aws

from handlers.ai_service import handler as ai

REGION = "us-east-1"


@pytest.fixture
def queues():
    with mock_aws():
        sqs = boto3.client("sqs", region_name=REGION)
        dlq_url = sqs.create_queue(QueueName="test-analysis-dlq")["QueueUrl"]
        dlq_arn = sqs.get_queue_attributes(QueueUrl=dlq_url, AttributeNames=["QueueArn"])[
            "Attributes"
        ]["QueueArn"]
        queue_url = sqs.create_queue(
            QueueName="test-analysis",
            Attributes={
                "RedrivePolicy": json.dumps(
                    {"deadLetterTargetArn": dlq_arn, "maxReceiveCount": "3"}
                )
            },
        )["QueueUrl"]
        yield sqs, queue_url, dlq_url


def _deliver(sqs, queue_url):
    """Do what the Lambda event source mapping does for one receive."""
    received = sqs.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=1).get("Messages", [])
    if not received:
        return None
    message = received[0]
    event = {"Records": [{"messageId": message["MessageId"], "body": message["Body"]}]}
    result = ai.lambda_handler(event, None)
    if result["batchItemFailures"]:
        # A reported failure is left on the queue and comes back. Visibility is
        # zeroed so the test does not wait out the timeout.
        sqs.change_message_visibility(
            QueueUrl=queue_url, ReceiptHandle=message["ReceiptHandle"], VisibilityTimeout=0
        )
    else:
        sqs.delete_message(QueueUrl=queue_url, ReceiptHandle=message["ReceiptHandle"])
    return result


def test_a_message_failing_every_attempt_lands_in_the_dead_letter_queue(queues, monkeypatch):
    sqs, queue_url, dlq_url = queues

    def broken(_body):
        raise RuntimeError("model unavailable")

    monkeypatch.setitem(ai.TASKS, "SCORE_APPLICATION", broken)
    sqs.send_message(
        QueueUrl=queue_url,
        MessageBody=json.dumps({"type": "SCORE_APPLICATION", "applicationId": "app_1"}),
    )

    attempts = 0
    while _deliver(sqs, queue_url) is not None:
        attempts += 1
        assert attempts <= 3, "the message was retried more than three times"

    assert attempts == 3
    moved = sqs.receive_message(QueueUrl=dlq_url).get("Messages", [])
    assert [json.loads(m["Body"])["applicationId"] for m in moved] == ["app_1"]


def test_a_message_nothing_handles_is_not_dropped(queues):
    sqs, queue_url, dlq_url = queues
    sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps({"type": "NOT_A_TASK"}))

    while _deliver(sqs, queue_url) is not None:
        pass

    assert len(sqs.receive_message(QueueUrl=dlq_url).get("Messages", [])) == 1


def test_a_handled_message_is_removed_and_only_the_failure_is_reported(monkeypatch):
    seen = []
    monkeypatch.setitem(ai.TASKS, "PARSE_CV", seen.append)

    result = ai.lambda_handler(
        {
            "Records": [
                {"messageId": "ok", "body": json.dumps({"type": "PARSE_CV", "cvId": "cv_1"})},
                {"messageId": "bad", "body": "not json"},
            ]
        },
        None,
    )

    assert result == {"batchItemFailures": [{"itemIdentifier": "bad"}]}
    assert seen == [{"type": "PARSE_CV", "cvId": "cv_1"}]
