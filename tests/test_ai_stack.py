"""SCRUM-23. The AI stack synthesises with its queue, dead letter queue and alarm."""
import aws_cdk as cdk
from aws_cdk.assertions import Match, Template

from infrastructure.ai_stack import MAX_RECEIVE_COUNT, AiStack
from infrastructure.config import Config
from infrastructure.persistence_stack import PersistenceStack


def _template() -> Template:
    app = cdk.App()
    config = Config()
    persistence = PersistenceStack(app, "test-persistence", config=config)
    stack = AiStack(app, "test-ai", config=config, persistence=persistence)
    return Template.from_stack(stack)


def test_analysis_queue_moves_failures_to_the_dead_letter_queue():
    template = _template()
    template.resource_count_is("AWS::SQS::Queue", 2)
    template.has_resource_properties(
        "AWS::SQS::Queue",
        {
            "QueueName": "jiat-dev-analysis",
            "RedrivePolicy": {
                "deadLetterTargetArn": {"Fn::GetAtt": [Match.string_like_regexp("AnalysisDlq"), "Arn"]},
                "maxReceiveCount": MAX_RECEIVE_COUNT,
            },
        },
    )
    template.has_resource_properties("AWS::SQS::Queue", {"QueueName": "jiat-dev-analysis-dlq"})


def test_ai_service_consumes_the_queue_one_message_at_a_time():
    template = _template()
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "FunctionName": "jiat-dev-ai-service",
            "Handler": "handlers.ai_service.handler.lambda_handler",
            "Runtime": "python3.12",
        },
    )
    template.has_resource_properties(
        "AWS::Lambda::EventSourceMapping",
        {
            "BatchSize": 1,
            "FunctionResponseTypes": ["ReportBatchItemFailures"],
            "EventSourceArn": {"Fn::GetAtt": [Match.string_like_regexp("AnalysisQueue"), "Arn"]},
        },
    )


def test_visibility_timeout_outlasts_the_function():
    template = _template()
    functions = template.find_resources(
        "AWS::Lambda::Function", {"Properties": {"FunctionName": "jiat-dev-ai-service"}}
    )
    (function,) = functions.values()
    queues = template.find_resources(
        "AWS::SQS::Queue", {"Properties": {"QueueName": "jiat-dev-analysis"}}
    )
    (queue,) = queues.values()
    assert queue["Properties"]["VisibilityTimeout"] >= function["Properties"]["Timeout"]


def test_alarm_fires_on_any_message_in_the_dead_letter_queue():
    template = _template()
    template.has_resource_properties(
        "AWS::CloudWatch::Alarm",
        {
            "MetricName": "ApproximateNumberOfMessagesVisible",
            "Namespace": "AWS/SQS",
            "Threshold": 1,
            "ComparisonOperator": "GreaterThanOrEqualToThreshold",
            "Dimensions": [
                {
                    "Name": "QueueName",
                    "Value": {"Fn::GetAtt": [Match.string_like_regexp("AnalysisDlq"), "QueueName"]},
                }
            ],
        },
    )
