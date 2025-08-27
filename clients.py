import boto3

class AWSClientFactory:


    @staticmethod
    def get_glue_client(testing: bool = False) -> boto3.client:
        """
        Returns a boto3 client for AWS Glue.

        Returns:
            boto3.client: AWS Glue client instance.
        """
        return boto3.client("glue") if not testing else boto3.client("glue", region_name="sa-east-1")