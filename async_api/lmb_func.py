from constructs import Construct
from aws_cdk import (
    aws_lambda as _lambda,
    aws_iam as _iam,
    aws_lambda_event_sources as _lambda_triggers
)

class AsyncApiLambda(Construct):

    def __check_sqs(self, **kwargs):
        sqs = kwargs.get("sqs_queue", None)
        if sqs is None:
            return
        self.lambda_policy.add_statements(
            _iam.PolicyStatement(
                actions=["sqs:SendMessage"],
                resources=[sqs]
            )
        )
        #KMS must be added to the policy if the queue is encrypted
        kms = kwargs.get("kms_key", None)
        if kms is None:
            return
        self.lambda_policy.add_statements(
            _iam.PolicyStatement(
                actions=[
                    "kms:Encrypt",
                    "kms:Decrypt",
                    "kms:ReEncrypt*",
                    "kms:GenerateDataKey",
                    "kms:DescribeKey"
                    ],
                resources=[kms]
            )
        )

    def __init__(self, 
                 scope: Construct, 
                 construct_id: str, 
                 table_arn: list[str],
                 code: _lambda.Code,
                 handler: str,
                 **kwargs) -> None:
        """
        Generates the lambda function with the role and policy attached
        to be able to access a dynamodb table.
        It also adds the code to the lambda function based on code and sets the corresponing handler.
        :param scope: The scope of the construct
        :param construct_id: The id of the construct
        :param table_arn: The arn of the dynamodb table
        :param code: The code of the lambda function
        :param handler: The handler of the lambda function
        :param kwargs: Keyword arguments passed on to the lambda function
            :param sqs_queue: The SQS queue to send messages to
            :param kms_key: The KMS key used for encryption by the queue
        """
        super().__init__(scope, construct_id)

        self.lambda_policy = _iam.Policy(
            self,
            "Policy",
            statements=[
                _iam.PolicyStatement(
                    actions=["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:UpdateItem"],
                    resources=table_arn
                )
            ]
        )
        # I leave the call to illustrate what is being created,
        # but it is not needed, since SQS takes care via
        # grant_send_messages
        #self.__check_sqs(**kwargs)
        self.lambda_role = _iam.Role(
            self,
            "Role",
            assumed_by=_iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                _iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole"),
            ]
        )

        self.lambda_policy.attach_to_role(self.lambda_role)
        
        self.function = _lambda.Function(
            self,
            "Lambda",
            code=code,
            handler=handler,
            runtime = _lambda.Runtime.PYTHON_3_13,
            role=self.lambda_role,
            environment=kwargs.get("environment", None)
        )
        if 'demo' in kwargs:
            trigger = _lambda_triggers.SqsEventSource(
                queue=kwargs.get("queue", None),
                batch_size=kwargs.get("batch_size", 1)
            )
            self.function.add_event_source(trigger)
