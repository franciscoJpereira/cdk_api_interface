#!/bin/bash

export CDK_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
export CDK_REGION=$(aws configure get region)
export CDK_DEMO="true"

echo "CDK_ACCOUNT=${CDK_ACCOUNT}"
echo "CDK_REGION=${CDK_REGION}"