import logging
import argparse
from botocore.exceptions import ClientError
from auth import init_client
from my_args import launch_arguments
from ec2.validate import validate_vpc, validate_subnet
from ec2.ami import get_latest_amazon_linux_3
from ec2.ssh_ip import get_external_ip
from ec2.sec_group import create_security_group
from ec2.key_pair import create_key_pair
from ec2.instance import launch_instance, wait_for_instance, check_ssh

logging.basicConfig(level=logging.INFO, format='%(message)s')


def setup_parser():
    parser = argparse.ArgumentParser(
        description="CLI tool to launch an EC2 instance.",
        prog="main.py"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.title = "commands"

    launch_parser = subparsers.add_parser("launch", help="Launch an EC2 instance.")
    launch_arguments(launch_parser)

    return parser


def main():
    ec2 = init_client()
    parser = setup_parser()
    args = parser.parse_args()

    try:
        if args.command == "launch":
            # Validate VPC and subnet
            if not validate_vpc(ec2, args.vpc_id):
                return
            if not validate_subnet(ec2, args.subnet_id, args.vpc_id):
                return

            # Get AMI
            ami_id = get_latest_amazon_linux_3(ec2)
            if not ami_id:
                return

            # Get SSH IP
            ssh_ip = args.custom_ssh_ip or get_external_ip()
            if not ssh_ip:
                return

            # Create key pair
            pem_file = create_key_pair(ec2, args.key_name)
            if not pem_file:
                return

            # Create security group
            sg_id = create_security_group(ec2, args.vpc_id, ssh_ip, args.instance_name)
            if not sg_id:
                return

            # Launch instance
            instance_id = launch_instance(ec2, ami_id, args.subnet_id, sg_id, args.key_name, args.instance_name)
            if not instance_id:
                return

            # Wait and check SSH
            public_ip = wait_for_instance(ec2, instance_id)
            if not public_ip:
                return

            check_ssh(public_ip)

            logging.info(f"\nDone! Connect with:")
            logging.info(f"  ssh -i {pem_file} ec2-user@{public_ip}")

    except ClientError as e:
        logging.error(f"AWS Error: {e}")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")


if __name__ == "__main__":
    main()