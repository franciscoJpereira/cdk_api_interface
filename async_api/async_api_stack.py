from aws_cdk import (
    # Duration,
    Duration,
    Stack,
    aws_lambda as _lambda,
    aws_apigateway as _apigw,
    aws_sqs as _sqs,
)
from .lmb_func import AsyncApiLambda
from .dyn_tbl import DynamoTables
from constructs import Construct

class AsyncApiQueue(Construct):
    def __init__(self, 
                 scope: Construct, 
                 construct_id: str, 
                 queue_name: str,
                 **kwargs) -> None:
        """
        For demo purposes, if a demo flag is added to kwargs, the queue will have a 30 seconds delivery delay
        """
        super().__init__(scope, construct_id)
        self.queue = _sqs.Queue(
            self,
            "Queue",
            queue_name=queue_name,
            encryption=_sqs.QueueEncryption.SQS_MANAGED if 'kms' not in kwargs else _sqs.QueueEncryption.KMS,
            encryption_master_key=kwargs['kms'] if 'kms' in kwargs else None,
            delivery_delay=Duration.seconds(0 if 'demo' not in kwargs else 30),
            visibility_timeout=Duration.seconds(300)
        )
        self.key_arn = self.queue.encryption_key.key_arn if 'kms' in kwargs else None
    
    def add_lambda_to_policy(self, lambda_fn: AsyncApiLambda):
        self.queue.grant_send_messages(lambda_fn.lambda_role)


class Lambdas(Construct):
    def __init__(self, 
                scope: Construct,
                construct_id: str,
                status_dynamo_arn: str,
                result_dynamo_arn: str,
                sqs_queue: AsyncApiQueue,
                **kwargs) -> None:
        super().__init__(scope, construct_id)

        self.worker = AsyncApiLambda(
            self,
            "Worker",
            table_arn=[status_dynamo_arn],
            code=_lambda.Code.from_asset("async_api/lambda/"),
            handler="handlers.worker_handler",
            environment={
                "QUEUE_URL": sqs_queue.queue.queue_url 
            }
        )

        self.result = AsyncApiLambda(
            self,
            "Result",
            table_arn=[result_dynamo_arn],
            code=_lambda.Code.from_asset("async_api/lambda_fn/"),
            handler="handlers.result_handler"
        )

        if 'demo' in kwargs:
            self.runner = AsyncApiLambda(
                self,
                "Runner",
                table_arn=[status_dynamo_arn, result_dynamo_arn],
                code=_lambda.Code.from_asset("async_api/lambda_fn/"),
                handler="handlers.demo_handler",
                environment={
                    "QUEUE_URL": sqs_queue.queue.queue_url 
                },
                demo=True,
                queue=sqs_queue.queue
            )

class AsyncApi(Construct):
    def __init__(self, 
                 scope: Construct, 
                 construct_id: str, 
                 worker_lambda: AsyncApiLambda,
                 result_lambda: AsyncApiLambda,
                 api_name: str = "async_api",
                 **kwargs) -> None:
        super().__init__(scope, construct_id)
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

        self.work_queue = AsyncApiQueue(
            self,
            "AsyncApiQueue",
            queue_name="async-api-work-queue",
            **kwargs 
        )

        self.lambdas = Lambdas(
            self,
            "AsyncApiLambda",
            status_dynamo_arn=self.dynamo.get_status_arn(),
            result_dynamo_arn=self.dynamo.get_result_arn(),
            sqs_queue=self.work_queue,
            **kwargs
        )
        self.work_queue.add_lambda_to_policy(self.lambdas.worker)
        if 'demo' in kwargs:
            self.work_queue.add_lambda_to_policy(self.lambdas.runner)

        self.api = AsyncApi(
            self,
            "AsyncRest",
            worker_lambda=self.lambdas.worker,
            result_lambda=self.lambdas.result,
        )