import logging
from botocore.exceptions import ClientError


def create_rds_security_group(ec2, vpc_id, instance_name):
    sg_name = f"{instance_name}-rds-sg"
    try:
        # Check if it already exists and delete it
        existing = ec2.describe_security_groups(
            Filters=[
                {"Name": "group-name", "Values": [sg_name]},
                {"Name": "vpc-id", "Values": [vpc_id]},
            ]
        )
        if existing["SecurityGroups"]:
            sg_id = existing["SecurityGroups"][0]["GroupId"]
            logging.info(f"Security group already exists, deleting: {sg_id}")
            ec2.delete_security_group(GroupId=sg_id)
            logging.info(f"Deleted existing security group: {sg_id}")

        sg = ec2.create_security_group(
            GroupName=sg_name,
            Description=f"Security group for RDS {instance_name}",
            VpcId=vpc_id,
        )
        sg_id = sg["GroupId"]
        ec2.create_tags(Resources=[sg_id], Tags=[{"Key": "Name", "Value": sg_name}])

        ec2.authorize_security_group_ingress(
            GroupId=sg_id,
            IpPermissions=[
                {
                    "IpProtocol": "tcp",
                    "FromPort": 3306,
                    "ToPort": 3306,
                    "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": "MySQL access from anywhere"}],
                }
            ],
        )
        logging.info(f"Security group created: {sg_id} (port 3306 open to all)")
        return sg_id
    except ClientError as e:
        logging.error(f"Security group error: {e.response['Error']['Message']}")
        return None