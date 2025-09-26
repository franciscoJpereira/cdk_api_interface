from constructs import Construct
from aws_cdk import (
    aws_dynamodb as _dynamodb
)

class DynamoTables(Construct):
    def __init__(self, 
                 scope: Construct, 
                 construct_id: str,
                 status_table_name: str = "async-api-status",
                 result_table_name: str = "async-api-result", 
                 **kwargs) -> None:
        """
        DynamoDB construct wrapper, just creates two tables
        """
        super().__init__(scope, construct_id, **kwargs)
        self.dyn_stat_table = _dynamodb.Table(
            self,
            "StatusTable",
            table_name=status_table_name,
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
            table_name=result_table_name,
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

