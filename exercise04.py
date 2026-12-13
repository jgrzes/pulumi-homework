# __main__.py

import pulumi
from components import RegionalBucket

# same as in exercise 3
regions = pulumi.Config().get_object("regions") or [
    "us-east-1",
    "us-west-2",
    "eu-west-1",
]

lifecycle_days = {
    "us-east-1": 90,
    "us-west-2": 120,
    "eu-west-1": 180,
}

buckets = {
    region: RegionalBucket(
        name=region,
        region=region,
        bucket_name_prefix="mlops",
        lifecycle_days=lifecycle_days[region],
    )
    for region in regions
}

pulumi.export(
    "bucket_names",
    {region: b.bucket.id for region, b in buckets.items()},
)

pulumi.export(
    "bucket_arns",
    {region: b.bucket.arn for region, b in buckets.items()},
)