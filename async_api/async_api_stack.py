from aws_cdk import (
    # Duration,
    Stack,
    aws_lambda as _lambda,
    aws_dynamodb as _dynamodb,
    aws_iam as _iam
)
from constructs import Construct

class DynamoTables(Construct):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        self.dyn_stat_table = _dynamodb.Table(
            self,
            "StatusTable",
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
            "ResultTable",
            table_name="async-api-result",
            encryption=_dynamodb.TableEncryption.AWS_MANAGED,
            partition_key=_dynamodb.Attribute(
                name="request_id",
                type=_dynamodb.AttributeType.STRING
            ),
            billing_mode=_dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl"
        )

    def get_status_arn(self) -> str:
        return self.dyn_stat_table.table_arn

    def get_result_arn(self) -> str:
        return self.dyn_result_table.table_arn

class Lambdas(Construct):
    def __init__(self, scope: Construct, construct_id: str, status_dynamo_arn: str, result_dynamo_arn: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.worker_lambda_policy = _iam.Policy(
            self,
            "WorkerPolicy",
            statements=[
                _iam.PolicyStatement(
                    actions=["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:UpdateItem"],
                    resources=[status_dynamo_arn]
                )
            ]
        )

        self.response_lambda_policy = _iam.Policy(
            self,
            "ResponsePolicy",
            statements=[
                _iam.PolicyStatement(
                    actions=["dynamodb:PutItem", "dynamodb:GetItem"],
                    resources=[result_dynamo_arn]
                )
            ]
        )

        self.worker_lambda_role = _iam.Role(
            self,
            "WorkerRole",
            assumed_by=_iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                _iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole"),
            ]
        )
        self.worker_lambda_policy.attach_to_role(self.worker_lambda_role)
        
        self.response_lambda_role = _iam.Role(
            self,
            "ResponseRole",
            assumed_by=_iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                _iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole"),
            ]
        )
        self.response_lambda_policy.attach_to_role(self.response_lambda_role)

        self.worker_lambda = _lambda.Function(
            self,
            "Worker",
            code=_lambda.Code.from_asset("async_api/lambda/"),
            handler="handlers.worker_handler", 
            runtime = _lambda.Runtime.PYTHON_3_13,
            role=self.worker_lambda_role
        )

        self.response_lambda = _lambda.Function(
            self,
            
            "Response",
            code=_lambda.Code.from_asset("async_api/lambda/"),
            handler="handlers.result_handler",
            runtime = _lambda.Runtime.PYTHON_3_13,
            role=self.response_lambda_role
        )

class AsyncApiStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.dynamo = DynamoTables(
            self,
            "AsyncApiTable"
        )        

        self.lambdas = Lambdas(
            self,
            "AsyncApiLambda",
            status_dynamo_arn=self.dynamo.get_status_arn(),
            result_dynamo_arn=self.dynamo.get_result_arn()
        )
