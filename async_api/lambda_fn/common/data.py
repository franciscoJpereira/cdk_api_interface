import boto3
import os
import json

client = boto3.client('sqs')
queue = os.environ.get("QUEUE_URL", None)

class SQS:

    def __init__(self, message: dict[str, any] = None):
        if queue is None:
            raise Exception("Queue url not found")
        if message is not None:
            self.message = message
            self.m_handle = None 

    def send_message(self, message: any):
        try:
            client.send_message(
                QueueUrl=queue,
                MessageBody=json.dumps(message)
            )
        except Exception as e:
            print(e)
            raise Exception(f"Client error while sending message to SQS: {e}")

    def remaining_messages(self) -> int:
        if self.message is None:
            return 0
        return len(self.message.get("Records"))

    def __ack_message(self):
        try:
            client.delete_message(
                QueueUrl=queue,
                ReceiptHandle=self.m_handle
            )
        except Exception as e:
            print(e)
            raise Exception(f"Client error while deleting message from SQS: {e}")
        self.m_handle = None

    def finish(self):
        if self.message is None or self.m_handle is None:
            return
        self.__ack_message()
        

    def get_message_body(self) -> str:
        if self.message is None or self.remaining_messages() == 0:
            raise Exception("No message to retrieve")
        if self.m_handle is not None:
            self.__ack_message()
        message = self.message.get("Records").pop()
        self.m_handle = message.get("receiptHandle")
        return message.get("body") 
    
    
