import pulumi
import pulumi_aws as aws

from lab_bucket import LabBucket


class RegionalBucket(pulumi.ComponentResource):
    def __init__(self, name: str, region: str, bucket_name_prefix: str, lifecycle_days: int = 90, opts=None):
        super().__init__("lab:index:RegionalBucket", name, {}, opts)

        child_opts = pulumi.ResourceOptions(parent=self)

        provider = aws.Provider(f"{name}-provider",
            region=region,
            opts=child_opts
        )

        resource_opts = pulumi.ResourceOptions(parent=self, provider=provider)

        self.bucket = LabBucket(
            f"{name}-bucket",
            region=region,
            tags={"Region": region},
            bucket_name_prefix=f"{bucket_name_prefix}-{name}",
            opts=pulumi.ResourceOptions(parent=self),
        )

        aws.s3.BucketVersioningV2(f"{name}-versioning",
            bucket=self.bucket.id,
            versioning_configuration=aws.s3.BucketVersioningV2VersioningConfigurationArgs(
                status="Enabled"
            ),
            opts=resource_opts
        )

        aws.s3.BucketLifecycleConfigurationV2(f"{name}-lifecycle",
            bucket=self.bucket.id,
            rules=[aws.s3.BucketLifecycleConfigurationV2RuleArgs(
                id="glacier-transition",
                status="Enabled",
                filter=aws.s3.BucketLifecycleConfigurationV2RuleFilterArgs(prefix=""),
                transitions=[aws.s3.BucketLifecycleConfigurationV2RuleTransitionArgs(
                    days=lifecycle_days,
                    storage_class="GLACIER"
                )]
            )],
            opts=resource_opts
        )

        self.register_outputs({
            "bucket_id": self.bucket.id,
            "bucket_arn": self.bucket.arn
        })
