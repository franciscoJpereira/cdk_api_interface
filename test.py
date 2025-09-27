from async_api.lambda_fn.common.status import poll_request_status, Request, Result

def main():
    req = Request.create("/weird-cars", "POST", {"model": "Civic", "maker": "Honda", "color": "light green"})
    poll_request_status(req.request_id)
    result = Result.retrieve(req.request_id)
    print(
        f"Request finished at: {result.result.get("finished")}",
        f"Body of the request: {result.result.get('body')}"
    )
    

if __name__ == "__main__":
    main()