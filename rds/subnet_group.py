import logging
from botocore.exceptions import ClientError


def create_subnet_group(rds, subnet_ids, instance_name):
    subnet_group_name = f"{instance_name}-subnet-group"
    try:
        # Check if it already exists and delete it
        existing = rds.describe_db_subnet_groups(DBSubnetGroupName=subnet_group_name)
        if existing["DBSubnetGroups"]:
            logging.info(f"Subnet group already exists, deleting: {subnet_group_name}")
            rds.delete_db_subnet_group(DBSubnetGroupName=subnet_group_name)
            logging.info(f"Deleted existing subnet group: {subnet_group_name}")
    except ClientError as e:
        if e.response["Error"]["Code"] != "DBSubnetGroupNotFoundFault":
            logging.error(f"Subnet group error: {e.response['Error']['Message']}")
            return None

    try:
        response = rds.create_db_subnet_group(
            DBSubnetGroupName=subnet_group_name,
            DBSubnetGroupDescription=f"Subnet group for {instance_name}",
            SubnetIds=subnet_ids,
            Tags=[{"Key": "Name", "Value": subnet_group_name}],
        )
        name = response["DBSubnetGroup"]["DBSubnetGroupName"]
        logging.info(f"Subnet group created: {name}")
        return name
    except ClientError as e:
        logging.error(f"Subnet group error: {e.response['Error']['Message']}")
        return None