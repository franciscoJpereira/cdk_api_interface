import boto3
import uuid
import os
import time
import json

client = boto3.client('dynamodb')

status_table = os.environ.get("STATUS_TABLE_NAME", "async-api-status") 
result_table = os.environ.get("RESULT_TABLE_NAME", "async-api-result")

PENDING = "PENDING"
RUNNING = "RUNNING" 
DONE    = "DONE" 
FAILED  = "FAILED"

SECONDS_PER_DAY = 24 * 60 * 60

"""
Table structure:
    status_table:
        request_id: str <partition key>
        path: str
        method: str
        body: any
        headers: json_string
        status: str
        last_update: int
        ttl: int
    result_table:
        request_id: str <partition key>
        result: any
        ttl: int
"""

class Request:
    def __init__(self,
                    path: str,
                    method: str,
                    body: any = {}, #Should be json serializable
                    headers: dict = {} 
                 ):
        self.path = path
        self.body = body
        self.method = method
        self.headers = headers
        self.request_id = uuid.uuid4()
        self.status = PENDING
        self.last_update = int(time.time())
        self.ttl = self.last_update + SECONDS_PER_DAY  

    @classmethod
    def create(cls, path: str, method: str, body: any = {}, headers: dict = {}) -> 'Request':
        request = cls(path, method, body, headers)
        request.__store()
        return request

    @classmethod
    def retrieve(cls, request_id: str) -> 'Request':
        try:
            response: dict[str, any] = client.get_item(
                TableName=status_table,
                Key={
                    'request_id': {
                        'S': request_id
                    }
                }
            )
        except Exception as e:
            print(e)
            raise Exception(f"Client error while calling DynamoDB: {e}")
        item = response.get('Item', None) 
        if item is None:
            raise Exception(f"No item found in DynamoDB for request_id: {request_id}")
        recovered = cls(
            path=item.get('path').get('S', None),
            method=item.get('method').get('S', None),
            body=json.loads(item.get('body').get('S', None)),
            headers=json.loads(item.get('headers').get('S', None)),
        )
        recovered.request_id = request_id
        recovered.status = item.get('r_status').get('S', None)
        recovered.last_update = int(item.get('last_update').get('N', None))
        recovered.ttl = int(item.get('ttl').get('N', None))
        return recovered

    def __update(self):
        try:
            client.update_item(
                TableName=status_table,
                Key={
                    'request_id': {
                        'S': self.request_id.__str__()
                    }
                },
                UpdateExpression="set r_status = :s, last_update = :lu",
                ExpressionAttributeValues={
                    ':s': {
                        'S': self.status
                    },
                    ':lu': {
                        'N': str(self.last_update)
                    }
                },
                ReturnValues="NONE"
            )
        except Exception as e:
            print(e)
            raise Exception(f"Client error while updating item in DynamoDB: {e}")

    def __store(self):
        try:
            client.put_item(
                TableName=status_table,
                Item={
                    'request_id': {
                        'S': self.request_id.__str__()
                    },
                    'path': {
                        'S': self.path
                    },
                    'method': {
                        'S': self.method
                    },
                    'body': {
                        'S': json.dumps(self.body)
                    },
                    'headers': {
                        'S': json.dumps(self.headers)
                    },
                    'r_status': {
                        'S': self.status
                    },
                    'last_update': {
                        'N': str(self.last_update)
                    },
                    'ttl': {
                        'N': str(self.ttl)
                    }
                }
            )
        except Exception as e:
            print(e)
            raise Exception(f"Client error while storing request DynamoDB: {e}")

    def update_status(self, new_status: str):
        self.status = new_status
        self.__update()

class Result:
    def __init__(self,
                    request_id: str,
                    result: dict
                 ):
            self.request_id = request_id
            self.result = result 

    @classmethod
    def retrieve(cls, request_id: str):
        pass
