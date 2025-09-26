from constructs import Construct
from aws_cdk import (
    aws_lambda as _lambda,
    aws_iam as _iam
)

class AsyncApiLambda(Construct):
    def __init__(self, 
                 scope: Construct, 
                 construct_id: str, 
                 table_arn: str,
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
        """
        super().__init__(scope, construct_id, **kwargs)

        self.lambda_policy = _iam.Policy(
            self,
            "Policy",
            statements=[
                _iam.PolicyStatement(
                    actions=["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:UpdateItem"],
                    resources=[table_arn]
                )
            ]
        )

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
            role=self.lambda_role
        )
