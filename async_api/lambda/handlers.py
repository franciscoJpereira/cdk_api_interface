import json
import time
from common.data import SQS
from common.status import Request, Result, RUNNING, DONE

def retrieve_request(request_id: str):
    if request_id is None:
        return {
            "statusCode": 400,
            "body": "Missing requestid query param"
        }
    try:
        req = Request.retrieve(request_id)
    except Exception as e:
        return {
            "statusCode": 400,
            "body": json.dumps({
                "error": str(e)
            })
        }
    return {
        "statusCode": 200,
        "body": req.to_json() 
    }

def worker_handler(event, context):
    path = event.get("path", None)
    if path is None:
        return {
            "statusCode": 400,
            "body": "Missing path"
        } 
    method = event.get("httpMethod", None)
    if method is None:
        return {
            "statusCode": 400,
            "body": "Missing httpMethod"
        }

    if path == "/reqstatus" and method == "GET":
        param = event.get("queryStringParameters", {})
        request_id = param.get("requestid", None)
        return retrieve_request(request_id)

    body = event.get("body", {})
    headers = event.get("headers", {})
    req = Request.create(path, method, body, headers)
    req_result = {
        "request_id": req.request_id
    }
    queue = SQS()
    queue.send_message(
       req_result 
    )
    return {
        "statusCode": 200,
        "body": json.dumps(req_result)
    } 

def result_handler(event, context):
    request_id = event.get("queryStringParameters", {}).get("requestid", None)
    if request_id is None:
        return {
            "statusCode": 400,
            "body": "Missing requestid query param"
        }
    try:
        result = Result.retrieve(request_id)
    except Exception as e:
        return {
            "statusCode": 400,
            "body": json.dumps({
                "error": str(e)
            })
        }
    return {
        'statusCode': 200,
        'body': result.to_json()
    }

def demo_handler(event, context):
    queue = SQS(message=event)
    while queue.remaining_messages() > 0:
        body = queue.get_message_body()
        parsed = json.loads(body)
        req = Request.retrieve(parsed.get("request_id")) #Now I've got all the data
        if req.status == RUNNING:
            req.update_status(DONE)
            Result.create(req.request_id, {
                "finished": f'{time.time()}',
                "body": req.to_json()
            })
        else:
            req.update_status(RUNNING)
            queue.send_message({
                "request_id": req.request_id
            })
    queue.finish() 
    return {
        'statusCode': 200,
        'result': "done"
    }