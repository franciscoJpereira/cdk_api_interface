#!/usr/bin/env python3
import os

import aws_cdk as cdk

from async_api.async_api_stack import AsyncApiStack

env = cdk.Environment(
    account=os.getenv('CDK_ACCOUNT', ""),
    region=os.getenv('CDK_REGION', "")
)

app = cdk.App()
kwargs = {} if os.getenv('CDK_DEMO', None) is None else {"demo": True}
AsyncApiStack(app, "AsyncApiStack", demo=True, env=env)

app.synth()
