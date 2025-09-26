import json
from common.status import Request, Result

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
    return {
        "statusCode": 200,
        "body": json.dumps({
            "request_id": req.request_id
        })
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