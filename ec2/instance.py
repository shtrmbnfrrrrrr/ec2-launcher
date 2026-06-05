import socket
import time
import logging
from botocore.exceptions import ClientError

def launch_instance(ec2, ami_id, subnet_id, sg_id, key_name, instance_name):
    try:
        response = ec2.run_instances(
            ImageId=ami_id,
            InstanceType="t2.micro",
            KeyName=key_name,
            MinCount=1,
            MaxCount=1,
            NetworkInterfaces=[
                {
                    "AssociatePublicIpAddress": True,
                    "DeviceIndex": 0,
                    "SubnetId": subnet_id,
                    "Groups": [sg_id],
                }
            ],
            TagSpecifications=[
                {
                    "ResourceType": "instance",
                    "Tags": [{"Key": "Name", "Value": instance_name}],
                }
            ],
        )
        instance = response["Instances"][0]
        instance_id = instance["InstanceId"]
        logging.info(f"Instance launched: {instance_id}")
        return instance_id
    except ClientError as e:
        logging.error(f"Instance launch error: {e.response['Error']['Message']}")
        return None


def wait_for_instance(ec2, instance_id):
    logging.info("Waiting for instance to be running...")
    try:
        waiter = ec2.get_waiter("instance_running")
        waiter.wait(InstanceIds=[instance_id])
        response = ec2.describe_instances(InstanceIds=[instance_id])
        instance = response["Reservations"][0]["Instances"][0]
        public_ip = instance.get("PublicIpAddress")
        logging.info(f"Instance is running. Public IP: {public_ip}")
        return public_ip
    except ClientError as e:
        logging.error(f"Error waiting for instance: {e.response['Error']['Message']}")
        return None


def check_ssh(ip, retries=10, delay=10):
    logging.info(f"Checking SSH connection on port 22 ({ip})...")
    for attempt in range(retries):
        try:
            sock = socket.create_connection((ip, 22), timeout=5)
            sock.close()
            logging.info(f"SSH port 22 is open on {ip}")
            return True
        except (socket.timeout, ConnectionRefusedError, OSError):
            logging.info(f"SSH not ready yet, retrying ({attempt + 1}/{retries})...")
            time.sleep(delay)
    logging.error("SSH port 22 did not open in time.")
    return False