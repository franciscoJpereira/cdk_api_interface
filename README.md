# AWS CDK API for interfacing with slow systems/long running tasks

This is my first CDK project, it was built as a way of learning how to use the AWS Python CDK library as well as a curiosity project to demonstrate how to interface with slow systems.

The main goal of the system is to provide an HTTP API that allows one to submit queries, push data or start tasks to systems that are either slow or will take their time to complete without the need for the calling system to wait for the result.

The system mantains the state of the requests, alongside their data and, finally, the result of the task.

This projects is by no means production ready, nor is it meant to be. A lot of tweaks can be made to the design to make it better or to fit different needs and use cases.

## How it works

It is built around an API hosted on AWS API Gateway, which is used as the interface to the system.
There are two lambda functions:

1. A worker lambda, used to handle the requests, set them to pending status and push them to the queue and to retrieve the status of a given request.
2. A result lambda, used to retrieve the result of a request.

Each of this lambdas is associated with a corresponding DynamoDB table, used to store the request and its result.

The worker lambda pushes requests to an SQS queue, from there and for demo purposes, a runner lambda receives the pushed requests after a 30 seconds delay, updates them to running and push them back to the queue.
Finally, after another 30 seconds, the runner will retrieve the request again and update it to done status, storing the result (just a timestamp and the body as a string) in the results table.

The diagram below shows an overview of the whole project:

![Diagram](assets/CDK_api_diagram.png)

## How to use

1. Bootstrap the account with the CDK toolkit if you haven't done it yet.

```bash
cdk bootstrap
```

2. Run deploy

```bash
cdk deploy
```

3. Test it

- For testing purposes, you can run the testing python script (test.py) to send a request, poll the status and retrieve the result.

### Recommendation

To avoid weird dependency issues, it's best to create a new virtual environment before even trying to run *cdk deploy*, you can do that by running the following commands.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
python test.py
```

If *source* fails, try

```bash
chmod +x venv/bin/activate
```
