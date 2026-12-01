from pathlib import Path

import aws_cdk as cdk
from aws_cdk import aws_dynamodb as ddb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs

BUILD_DIR = Path(__file__).parent / ".build" / "lambda"
MODELS = ["anthropic.claude-sonnet-4-6", "anthropic.claude-haiku-4-5-20251001-v1:0"]


class BurdenOfProofStack(cdk.Stack):
    def __init__(self, scope, construct_id, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        table = ddb.Table(
            self,
            "VerdictCache",
            partition_key=ddb.Attribute(
                name="claim_hash", type=ddb.AttributeType.STRING
            ),
            billing_mode=ddb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="expires_at",
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )

        fn = lambda_.Function(
            self,
            "CheckerFn",
            runtime=lambda_.Runtime.PYTHON_3_13,
            architecture=lambda_.Architecture.ARM_64,
            handler="handler.handler",
            code=lambda_.Code.from_asset(str(BUILD_DIR)),
            memory_size=1024,
            timeout=cdk.Duration.seconds(180),
            environment={"CACHE_TABLE": table.table_name},
            log_retention=logs.RetentionDays.ONE_WEEK,
        )
        table.grant_read_write_data(fn)

        # Global inference profiles route to the foundation model in any region, so the
        # model ARNs use a region wildcard.
        fn.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                ],
                resources=[
                    f"arn:aws:bedrock:*:{self.account}:inference-profile/global.{m}"
                    for m in MODELS
                ]
                + [f"arn:aws:bedrock:*::foundation-model/{m}" for m in MODELS],
            )
        )

        url = fn.add_function_url(
            auth_type=lambda_.FunctionUrlAuthType.NONE,
            invoke_mode=lambda_.InvokeMode.BUFFERED,
        )
        cdk.CfnOutput(self, "AppUrl", value=url.url)
        cdk.CfnOutput(self, "TableName", value=table.table_name)


app = cdk.App()
BurdenOfProofStack(
    app,
    "BurdenOfProofStack",
    env=cdk.Environment(account="536336679493", region="us-west-2"),
)
app.synth()
