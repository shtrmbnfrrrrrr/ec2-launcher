import logging
from botocore.exceptions import ClientError

def create_security_group(ec2, vpc_id, ssh_ip, instance_name):
    try:
        sg = ec2.create_security_group(
            GroupName=f"{instance_name}-sg",
            Description=f"Security group for {instance_name}",
            VpcId=vpc_id,
        )
        sg_id = sg["GroupId"]
        ec2.create_tags(Resources=[sg_id], Tags=[{"Key": "Name", "Value": f"{instance_name}-sg"}])

        ec2.authorize_security_group_ingress(
            GroupId=sg_id,
            IpPermissions=[
                {
                    "IpProtocol": "tcp",
                    "FromPort": 22,
                    "ToPort": 22,
                    "IpRanges": [{"CidrIp": ssh_ip, "Description": "SSH access"}],
                }
            ],
        )
        logging.info(f"Security group created: {sg_id} (SSH allowed from {ssh_ip})")
        return sg_id
    except ClientError as e:
        logging.error(f"Security group error: {e.response['Error']['Message']}")
        return None