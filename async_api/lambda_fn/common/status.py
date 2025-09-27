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

# Status table attributes
REQ_ID = "request_id"
PATH = "path"
METHOD = "method"
BODY = "body"
HEADERS = "headers"
STATUS = "r_status"
LAST_UPDATE = "last_update"
TTL = "ttl"

# Result table only attributes
RESULT = "result"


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
        self.request_id = uuid.uuid4().__str__()
        self.status = PENDING
        self.last_update = int(time.time())
        self.ttl = self.last_update + SECONDS_PER_DAY  

    def __dict__(self):
        return {
            PATH: self.path,
            METHOD: self.method,
            BODY: self.body,
            HEADERS: self.headers,
            REQ_ID: self.request_id,
            STATUS: self.status,
            LAST_UPDATE: self.last_update,
            TTL: self.ttl
        }

    def to_json(self) -> str:
        return json.dumps(self.__dict__())        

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
                    REQ_ID: {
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
            path=item.get(PATH).get('S', None), 
            method=item.get(METHOD).get('S', None),
            body=json.loads(item.get(BODY).get('S', None)),
            headers=json.loads(item.get(HEADERS).get('S', None)),
        )
        recovered.request_id = request_id
        recovered.status = item.get(STATUS).get('S', None)
        recovered.last_update = int(item.get(LAST_UPDATE).get('N', None))
        recovered.ttl = int(item.get(TTL).get('N', None))
        return recovered

    def __update(self):
        try:
            client.update_item(
                TableName=status_table,
                Key={
                    REQ_ID: {
                        'S': self.request_id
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
                    REQ_ID: {
                        'S': self.request_id
                    },
                    PATH: {
                        'S': self.path
                    },
                    METHOD: {
                        'S': self.method
                    },
                    BODY: {
                        'S': json.dumps(self.body)
                    },
                    HEADERS: {
                        'S': json.dumps(self.headers)
                    },
                    STATUS: {
                        'S': self.status
                    },
                    LAST_UPDATE: {
                        'N': str(self.last_update)
                    },
                    TTL: {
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
        self.ttl = int(time.time()) + SECONDS_PER_DAY

    def __dict__(self):
        return {
            REQ_ID: self.request_id,
            RESULT: self.result,
            TTL: self.ttl
        }

    def to_json(self) -> str:
        return json.dumps(self.__dict__())

    @classmethod
    def create(cls, request_id: str, result: any) -> 'Result':
        new_r = cls(request_id, result)
        new_r.__store() 
        return new_r 

    def __store(self):
        try:
            client.put_item(
                TableName=result_table,
                Item={
                    REQ_ID: {
                        'S': self.request_id
                    },
                    RESULT: {
                        'S': json.dumps(self.result)
                    },
                    TTL: {
                        'N': str(self.ttl)
                    }

                }
            )
        except Exception as e:
            print(e)
            raise Exception(f"Client error while storing request at DynamoDB: {e}")
    

    @classmethod
    def retrieve(cls, request_id: str) -> 'Result':
        try:
            result: dict[str, any] = client.get_item(
                TableName=result_table,
                Key={
                    REQ_ID: {
                        'S': request_id
                    }
                }
            ).get('Item', None)
        except Exception as e:
            print(e)
            raise Exception(f"Client error while retrieving from results table: {e}")
        if result is None:
            raise Exception(f"No result found for request_id: {request_id}")
        retrieved = cls(
            request_id=request_id,
            result=json.loads(result.get(RESULT).get('S', None))
        )
        retrieved.ttl = int(result.get(TTL).get('N', 0))
        return retrieved 

def poll_request_status(request_id: str) -> str:
    while True:
        result = Request.retrieve(request_id)
        print(result.status)
        time.sleep(5)
        if result.status == DONE:
            return