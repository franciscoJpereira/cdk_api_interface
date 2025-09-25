from aws_cdk import (
    # Duration,
    Stack,
    aws_lambda as _lambda,
    aws_dynamodb as _dynamodb,
    aws_iam as _iam
)
from constructs import Construct

class AsyncApiStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.dyn_stat_table = _dynamodb.Table(
            self,
            "AsyncApiStatusTable",
            table_name="async-api-status",
            encryption=_dynamodb.TableEncryption.AWS_MANAGED,
            partition_key=_dynamodb.Attribute(
                name="request_id",
                type=_dynamodb.AttributeType.STRING
            ),
            billing_mode=_dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl"
        ) 

        self.dyn_result_table = _dynamodb.Table(
            self,
            "AsyncApiResultTable",
            table_name="async-api-result",
            encryption=_dynamodb.TableEncryption.AWS_MANAGED,
            partition_key=_dynamodb.Attribute(
                name="request_id",
                type=_dynamodb.AttributeType.STRING
            ),
            billing_mode=_dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl"
        )

        self.worker_lambda_policy = _iam.Policy(
            self,
            "AsyncApiWorkerLambdaPolicy",
            statements=[
                _iam.PolicyStatement(
                    actions=["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:UpdateItem"],
                    resources=[self.dyn_stat_table.table_arn]
                )
            ]
        )

        self.response_lambda_policy = _iam.Policy(
            self,
            "AsyncApiResponseLambdaPolicy",
            statements=[
                _iam.PolicyStatement(
                    actions=["dynamodb:PutItem", "dynamodb:GetItem"],
                    resources=[self.dyn_result_table.table_arn]
                )
            ]
        )

        self.worker_lambda_role = _iam.Role(
            self,
            "AsyncApiWorkerLambdaRole",
            assumed_by=_iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                _iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole"),
            ]
        )
        self.worker_lambda_policy.attach_to_role(self.worker_lambda_role)
        
        self.response_lambda_role = _iam.Role(
            self,
            "AsyncApiResponseLambdaRole",
            assumed_by=_iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                _iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole"),
            ]
        )
        self.response_lambda_policy.attach_to_role(self.response_lambda_role)

        self.worker_lambda = _lambda.Function(
            self,
            "AsyncApiWorkerLambda",
            code=_lambda.Code.from_asset("async_api/lambda/"),
            handler="handlers.worker_handler", 
            runtime = _lambda.Runtime.PYTHON_3_13,
            role=self.worker_lambda_role
        )

        self.response_lambda = _lambda.Function(
            self,
            
            "AsyncApiResponseLambda",
            code=_lambda.Code.from_asset("async_api/lambda/"),
            handler="handlers.result_handler",
            runtime = _lambda.Runtime.PYTHON_3_13,
            role=self.response_lambda_role
        )