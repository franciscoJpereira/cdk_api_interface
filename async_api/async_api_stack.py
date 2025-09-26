from aws_cdk import (
    # Duration,
    Stack,
    aws_lambda as _lambda,
    aws_apigateway as _apigw
)
from .lmb_func import AsyncApiLambda
from .dyn_tbl import DynamoTables
from constructs import Construct

class Lambdas(Construct):
    def __init__(self, scope: Construct, construct_id: str, status_dynamo_arn: str, result_dynamo_arn: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.worker = AsyncApiLambda(
            self,
            "Worker",
            table_arn=status_dynamo_arn,
            code=_lambda.Code.from_asset("async_api/lambda/"),
            handler="handlers.worker_handler"
        )

        self.result = AsyncApiLambda(
            self,
            "Result",
            table_arn=result_dynamo_arn,
            code=_lambda.Code.from_asset("async_api/lambda/"),
            handler="handlers.result_handler"
        )

class AsyncApi(Construct):
    def __init__(self, 
                 scope: Construct, 
                 construct_id: str, 
                 worker_lambda: AsyncApiLambda,
                 result_lambda: AsyncApiLambda,
                 api_name: str = "async_api",
                 **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        self.api = _apigw.RestApi(
            self,
            "API",
            rest_api_name=api_name,
            endpoint_types=[_apigw.EndpointType.REGIONAL]
        )
        #Not adding a domain name yet, but could try configuring it
        self.worker_integration = _apigw.LambdaIntegration(
            worker_lambda.function,
            proxy=True
        )
        self.result_integration = _apigw.LambdaIntegration(
            result_lambda.function,
            proxy=True
        )
        self.proxy_resource = self.api.root.add_resource(
            "{proxy+}",
            default_cors_preflight_options=_apigw.CorsOptions(
                allow_origins=_apigw.Cors.ALL_ORIGINS,
                allow_methods=["POST", "GET", "PUT", "DELETE", "PATCH"],
                allow_headers=["Content-Type", "Authorization", "X-Api-Key"]
            ),
        )
        self.result_resource = self.api.root.add_resource(
            "reqresult",
            default_cors_preflight_options=_apigw.CorsOptions(
                allow_origins=_apigw.Cors.ALL_ORIGINS,
                allow_methods=["GET"],
                allow_headers=["Content-Type", "Authorization", "X-Api-Key"]
            ),
        ) 
        self.result_resource.add_method(
            "GET",
            self.result_integration
        )
        self.proxy_resource.add_method(
            "ANY",
            self.worker_integration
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

        self.api = AsyncApi(
            self,
            "AsyncRest",
            worker_lambda=self.lambdas.worker,
            result_lambda=self.lambdas.result,
        )