import logging
from botocore.exceptions import ClientError

def validate_vpc(ec2, vpc_id):
    try:
        response = ec2.describe_vpcs(VpcIds=[vpc_id])
        if not response["Vpcs"]:
            logging.error(f"VPC '{vpc_id}' not found.")
            return False
        logging.info(f"VPC validated: {vpc_id}")
        return True
    except ClientError as e:
        logging.error(f"VPC validation error: {e.response['Error']['Message']}")
        return False

def validate_subnet(ec2, subnet_id, vpc_id):
    try:
        response = ec2.describe_subnets(SubnetIds=[subnet_id])
        if not response["Subnets"]:
            logging.error(f"Subnet '{subnet_id}' not found.")
            return False
        subnet_vpc = response["Subnets"][0]["VpcId"]
        if subnet_vpc != vpc_id:
            logging.error(f"Subnet '{subnet_id}' does not belong to VPC '{vpc_id}'.")
            return False
        logging.info(f"Subnet validated: {subnet_id}")
        return True
    except ClientError as e:
        logging.error(f"Subnet validation error: {e.response['Error']['Message']}")
        return False