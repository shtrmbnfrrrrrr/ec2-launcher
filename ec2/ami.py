import logging
from botocore.exceptions import ClientError

def get_latest_amazon_linux_3(ec2):
    try:
        response = ec2.describe_images(
            Owners=["amazon"],
            Filters=[
                {"Name": "name", "Values": ["al2023-ami-*-x86_64"]},
                {"Name": "state", "Values": ["available"]},
                {"Name": "architecture", "Values": ["x86_64"]},
            ],
        )
        images = sorted(response["Images"], key=lambda x: x["CreationDate"], reverse=True)
        if not images:
            logging.error("No Amazon Linux 3 AMI found.")
            return None
        ami_id = images[0]["ImageId"]
        logging.info(f"Latest Amazon Linux 3 AMI: {ami_id}")
        return ami_id
    except ClientError as e:
        logging.error(f"AMI lookup error: {e.response['Error']['Message']}")
        return None