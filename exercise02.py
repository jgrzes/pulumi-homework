import json

import pulumi
import pulumi_aws as aws

from lab_bucket import LabBucket


bucket = LabBucket(
    "lab-bucket",
    region=aws.config.region or "us-east-1",
    tags={"Name": "pulumi-lab"},
    opts=pulumi.ResourceOptions(aliases=[pulumi.Alias(type_="aws:s3/bucket:Bucket")]),
)

uploaded_file = aws.s3.BucketObject(
    "hello-file",
    bucket=bucket.id,
    key="hello.txt",
    content="Hello from Pulumi!",
    content_type="text/plain",
)

website = aws.s3.BucketWebsiteConfigurationV2(
    "website",
    bucket=bucket.id,
    index_document=aws.s3.BucketWebsiteConfigurationV2IndexDocumentArgs(suffix="index.html"),
)

pab = aws.s3.BucketPublicAccessBlock(
    "public-access-block",
    bucket=bucket.id,
    block_public_acls=False,
    block_public_policy=False,
    ignore_public_acls=False,
    restrict_public_buckets=False,
)

policy_document = bucket.arn.apply(lambda arn: json.dumps({
    "Version": "2012-10-17",
    "Statement": [{
        "Effect": "Allow",
        "Principal": "*",
        "Action": "s3:GetObject",
        "Resource": f"{arn}/*",
    }],
}))

bucket_policy = aws.s3.BucketPolicy(
    "bucket-policy",
    bucket=bucket.id,
    policy=policy_document,
    opts=pulumi.ResourceOptions(depends_on=[pab]),
)

index_html = aws.s3.BucketObject(
    "index-html",
    bucket=bucket.id,
    key="index.html",
    content="<!doctype html><html><head><title>Pulumi lab</title></head>"
            "<body><h1>Hello from Pulumi!</h1></body></html>",
    content_type="text/html",
)

pulumi.export("bucket_name", bucket.id)
pulumi.export("bucket_arn", bucket.arn)
pulumi.export("website_url", pulumi.Output.concat("http://", website.website_endpoint))
