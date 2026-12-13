import pulumi
import pulumi_aws as aws

from lab_bucket import LabBucket

# I had to limit it to 2 regions because of Learner Lab limitations
regions = pulumi.Config().get_object("regions") or ["us-east-1", "us-west-2", "eu-west-1"]
buckets = {}

for region in regions:
    provider = aws.Provider(f"provider-{region}", region=region)

    bucket = LabBucket(
        f"bucket-{region}",
        region=region,
        tags={"Region": region},
    )

    aws.s3.BucketLifecycleConfigurationV2(
        f"lifecycle-{region}",
        bucket=bucket.id,
        rules=[
            aws.s3.BucketLifecycleConfigurationV2RuleArgs(
                id="glacier-transition",
                status="Enabled",
                filter=aws.s3.BucketLifecycleConfigurationV2RuleFilterArgs(
                    prefix="",
                ),
                transitions=[
                    aws.s3.BucketLifecycleConfigurationV2RuleTransitionArgs(
                        days=90,
                        storage_class="GLACIER",
                    )
                ],
            )
        ],
        opts=pulumi.ResourceOptions(provider=provider),
    )

    aws.s3.BucketVersioningV2(f"versioning-{region}",
        bucket=bucket.id,
        versioning_configuration=aws.s3.BucketVersioningV2VersioningConfigurationArgs(
            status="Enabled"
        ),
        opts=pulumi.ResourceOptions(provider=provider)
    )

    buckets[region] = bucket

pulumi.export("bucket_names", {region: bucket.id for region, bucket in buckets.items()})
pulumi.export("bucket_arns", {region: bucket.arn for region, bucket in buckets.items()})
