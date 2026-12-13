"""Minimal S3 bucket provider for AWS Academy, without Object Lock API calls."""

from uuid import uuid4

import boto3
import pulumi
from botocore.exceptions import ClientError
from pulumi.dynamic import (
    CheckResult,
    CreateResult,
    DiffResult,
    ReadResult,
    Resource,
    ResourceProvider,
    UpdateResult,
)


class LabBucketProvider(ResourceProvider):
    def check(self, olds, news):
        prefix = news.get("bucket_name_prefix", "lab-bucket")
        if not news.get("bucket"):
            same_prefix = prefix == olds.get("bucket_name_prefix", "lab-bucket")
            news["bucket"] = olds.get("bucket") if same_prefix else None
            news["bucket"] = news["bucket"] or f"{prefix}-{uuid4().hex[:12]}"
        return CheckResult(news, [])

    def diff(self, id, olds, news):
        replaces = [
            key for key in ("bucket", "region")
            if olds.get(key) is not None and olds[key] != news[key]
        ]
        return DiffResult(
            changes=bool(replaces) or olds.get("tags") != news["tags"] or "region" not in olds,
            replaces=replaces,
        )

    def create(self, props):
        client = boto3.client("s3", region_name=props["region"])
        args = {"Bucket": props["bucket"]}
        if props["region"] != "us-east-1":
            args["CreateBucketConfiguration"] = {"LocationConstraint": props["region"]}
        client.create_bucket(**args)
        try:
            self._set_tags(client, props["bucket"], props["tags"])
        except Exception:
            client.delete_bucket(Bucket=props["bucket"])
            raise
        return CreateResult(props["bucket"], self._outputs(props))

    def read(self, id, props):
        client = boto3.client("s3", region_name=props.get("region", "us-east-1"))
        try:
            client.head_bucket(Bucket=id)
        except ClientError as error:
            if error.response["Error"]["Code"] in ("404", "NoSuchBucket"):
                return ReadResult()
            raise
        try:
            tag_set = client.get_bucket_tagging(Bucket=id)["TagSet"]
        except ClientError as error:
            if error.response["Error"]["Code"] != "NoSuchTagSet":
                raise
            tag_set = []
        return ReadResult(id, self._outputs({
            **props,
            "bucket": id,
            "tags": {tag["Key"]: tag["Value"] for tag in tag_set},
        }))

    def update(self, id, olds, news):
        client = boto3.client("s3", region_name=news["region"])
        self._set_tags(client, id, news["tags"])
        return UpdateResult(self._outputs(news))

    def delete(self, id, props):
        client = boto3.client("s3", region_name=props["region"])
        try:
            # Pulumi deletes managed objects first; unmanaged files prevent deletion.
            client.delete_bucket(Bucket=id)
        except ClientError as error:
            if error.response["Error"]["Code"] != "NoSuchBucket":
                raise

    @staticmethod
    def _set_tags(client, bucket, tags):
        if tags:
            client.put_bucket_tagging(
                Bucket=bucket,
                Tagging={"TagSet": [{"Key": key, "Value": value} for key, value in tags.items()]},
            )
        else:
            client.delete_bucket_tagging(Bucket=bucket)

    @staticmethod
    def _outputs(props):
        return {**props, "arn": f"arn:aws:s3:::{props['bucket']}"}


class LabBucket(Resource):
    arn: pulumi.Output[str]
    bucket: pulumi.Output[str]

    def __init__(self, name, region, tags, opts=None, *, bucket_name_prefix="lab-bucket"):
        super().__init__(LabBucketProvider(), name, {
            "bucket": None,
            "region": region,
            "tags": tags,
            "bucket_name_prefix": bucket_name_prefix,
            "arn": None,
        }, opts)
