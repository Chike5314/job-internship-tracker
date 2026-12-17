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


# ---------------------------------------------------------------------------
# SCRUM-23 #12: one model, one bucket prefix
# ---------------------------------------------------------------------------

ENV = cdk.Environment(account="123456789012", region="us-east-1")


def _policy_statements():
    app = cdk.App()
    config = Config()
    persistence = PersistenceStack(app, "test-persistence", config=config, env=ENV)
    stack = AiStack(app, "test-ai", config=config, persistence=persistence, env=ENV)
    policies = Template.from_stack(stack).find_resources("AWS::IAM::Policy")
    statements = []
    for policy in policies.values():
        statements.extend(policy["Properties"]["PolicyDocument"]["Statement"])
    return {s.get("Sid"): s for s in statements if s.get("Sid")}


def _as_list(value):
    return value if isinstance(value, list) else [value]


def test_bedrock_grant_names_only_the_configured_profile_and_its_model():
    statements = _policy_statements()
    profile = statements["InvokeInferenceProfile"]
    assert profile["Action"] == "bedrock:InvokeModel"
    assert profile["Resource"] == (
        "arn:aws:bedrock:us-east-1:123456789012:"
        "inference-profile/us.anthropic.claude-haiku-5-5"
    )

    model = statements["InvokeModelThroughProfile"]
    assert model["Action"] == "bedrock:InvokeModel"
    assert sorted(_as_list(model["Resource"])) == [
        f"arn:aws:bedrock:{region}::foundation-model/anthropic.claude-haiku-5-5"
        for region in ("us-east-1", "us-east-2", "us-west-2")
    ]
    assert model["Condition"] == {
        "StringEquals": {"bedrock:InferenceProfileArn": profile["Resource"]}
    }


def test_model_id_comes_from_context_not_code():
    app = cdk.App(context={"bedrockModelId": "us.anthropic.claude-sonnet-5-5"})
    config = Config.from_context(app)
    persistence = PersistenceStack(app, "p", config=config, env=ENV)
    stack = AiStack(app, "a", config=config, persistence=persistence, env=ENV)
    template = Template.from_stack(stack)
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {"Environment": {"Variables": Match.object_like(
            {"BEDROCK_MODEL_ID": "us.anthropic.claude-sonnet-5-5"}
        )}},
    )
    assert "claude-haiku" not in str(template.to_json())


def test_documents_read_is_limited_to_the_cv_prefix():
    from common.storage import PREFIXES
    from infrastructure.ai_stack import CV_PREFIX

    assert PREFIXES["cv"] == CV_PREFIX
    read = _policy_statements()["ReadCvs"]
    assert read["Action"] == "s3:GetObject"
    parts = read["Resource"]["Fn::Join"][1]
    assert "DocumentsBucket" in parts[0]["Fn::ImportValue"]
    assert parts[1:] == ["/cvs/*"]


def test_no_action_is_a_wildcard_and_only_textract_has_a_star_resource():
    """Covers the statements this task adds; CDK's own (SQS, X-Ray) carry no Sid."""
    for sid, statement in _policy_statements().items():
        for action in _as_list(statement["Action"]):
            assert "*" not in action, (sid, action)
        if statement["Resource"] == "*":
            # DetectDocumentText has no resource type in IAM.
            assert sid == "DetectCvText"
            assert statement["Action"] == "textract:DetectDocumentText"
