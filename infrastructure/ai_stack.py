"""AI work, kept apart from every request path.

The `ai_service` function reads from its own analysis queue, so a slow or failing
model never holds up a submission, a status change or a page load. A message the
function fails on three times moves to the dead letter queue, where an alarm
picks it up, rather than being retried forever or dropped.

Bedrock and Textract permissions and the switch that turns AI off are added by
the next two SCRUM-23 tasks. Nothing in this stack calls a model yet.
"""
import aws_cdk as cdk
from aws_cdk import (
    aws_cloudwatch as cloudwatch,
    aws_lambda as lambda_,
    aws_lambda_event_sources as event_sources,
    aws_logs as logs,
    aws_sqs as sqs,
)
from constructs import Construct

from infrastructure.config import Config
from infrastructure.persistence_stack import PersistenceStack

RUNTIME = lambda_.Runtime.PYTHON_3_12

# How many times a message is tried before it moves to the dead letter queue.
MAX_RECEIVE_COUNT = 3

# Long enough for one Textract call and one model call in Phase 1. The queue's
# visibility timeout has to be at least the function's timeout, or a message
# still being worked on reappears and is processed twice.
FUNCTION_TIMEOUT_SECONDS = 120
VISIBILITY_TIMEOUT_SECONDS = FUNCTION_TIMEOUT_SECONDS * 6


class AiStack(cdk.Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        config: Config,
        persistence: PersistenceStack,
        **kwargs,
    ):
        super().__init__(scope, construct_id, **kwargs)
        self.config = config
        # Tables and the documents bucket are wired in by the tasks that read
        # them, so this stack takes no dependency it does not use yet.
        self.persistence = persistence

        self.analysis_dlq = sqs.Queue(
            self,
            "AnalysisDlq",
            queue_name=f"{config.prefix}-analysis-dlq",
            retention_period=cdk.Duration.days(14),
            enforce_ssl=True,
        )

        self.analysis_queue = sqs.Queue(
            self,
            "AnalysisQueue",
            queue_name=f"{config.prefix}-analysis",
            visibility_timeout=cdk.Duration.seconds(VISIBILITY_TIMEOUT_SECONDS),
            retention_period=cdk.Duration.days(4),
            enforce_ssl=True,
            dead_letter_queue=sqs.DeadLetterQueue(
                max_receive_count=MAX_RECEIVE_COUNT, queue=self.analysis_dlq
            ),
        )

        function_name = f"{config.prefix}-ai-service"
        log_group = logs.LogGroup(
            self,
            "ai-service-logs",
            log_group_name=f"/aws/lambda/{function_name}",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )
        self.ai_fn = lambda_.Function(
            self,
            "ai-service",
            function_name=function_name,
            runtime=RUNTIME,
            code=lambda_.Code.from_asset("src"),
            handler="handlers.ai_service.handler.lambda_handler",
            memory_size=1024,
            timeout=cdk.Duration.seconds(FUNCTION_TIMEOUT_SECONDS),
            environment={
                "STAGE": config.stage,
                "POWERTOOLS_LOG_LEVEL": "INFO" if config.is_production else "DEBUG",
            },
            log_group=log_group,
            tracing=lambda_.Tracing.ACTIVE,
        )

        # A batch of one: each message is a CV or an application, and a failure
        # on one should never send its neighbours round again.
        self.ai_fn.add_event_source(
            event_sources.SqsEventSource(
                self.analysis_queue,
                batch_size=1,
                report_batch_item_failures=True,
            )
        )

        # Anything in the dead letter queue is work the AI gave up on. The
        # feature it belonged to keeps working with its result shown as pending,
        # so nobody notices unless something says so.
        self.analysis_dlq_alarm = cloudwatch.Alarm(
            self,
            "AnalysisDlqAlarm",
            alarm_name=f"{config.prefix}-analysis-dlq-not-empty",
            alarm_description=(
                "AI analysis messages failed three times and moved to the dead "
                "letter queue. Inspect them, fix the cause and redrive."
            ),
            metric=self.analysis_dlq.metric_approximate_number_of_messages_visible(
                period=cdk.Duration.minutes(5),
                statistic="Maximum",
            ),
            threshold=1,
            evaluation_periods=1,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )

        cdk.CfnOutput(self, "AnalysisQueueUrl", value=self.analysis_queue.queue_url)
        cdk.CfnOutput(self, "AnalysisDlqUrl", value=self.analysis_dlq.queue_url)
