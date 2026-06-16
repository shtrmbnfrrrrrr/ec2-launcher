import logging
import argparse
from botocore.exceptions import ClientError
from auth import init_client, init_rds, init_dynamo
from my_args import create_vpc_arguments, destroy_vpc_arguments, launch_arguments, create_rds_arguments, scale_rds_arguments, snapshot_rds_arguments
from vpc.create import create_vpc
from vpc.destroy import destroy_vpc
from ec2.validate import validate_vpc, validate_subnet
from ec2.ami import get_latest_amazon_linux_3
from ec2.ssh_ip import get_external_ip
from ec2.sec_group import create_security_group
from ec2.key_pair import create_key_pair
from ec2.instance import launch_instance, wait_for_instance, check_ssh
from rds.security_group import create_rds_security_group
from rds.subnet_group import create_subnet_group
from rds.instance import create_rds_instance, wait_for_rds
from rds.scale import scale_rds
from rds.dynamo import list_dynamodb_tables
from rds.snapshot import create_snapshot

logging.basicConfig(level=logging.INFO, format='%(message)s')


def setup_parser():
    parser = argparse.ArgumentParser(
        description="CLI tool to manage VPC, EC2 and RDS.",
        prog="main.py"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.title = "commands"

    vpc_parser = subparsers.add_parser("create-vpc", help="Create a VPC with subnets.")
    create_vpc_arguments(vpc_parser)

    destroy_parser = subparsers.add_parser("destroy-vpc", help="Destroy a VPC and all its resources.")
    destroy_vpc_arguments(destroy_parser)

    launch_parser = subparsers.add_parser("launch", help="Launch an EC2 instance.")
    launch_arguments(launch_parser)

    rds_parser = subparsers.add_parser("create-rds", help="Create an RDS MySQL instance.")
    create_rds_arguments(rds_parser)

    scale_parser = subparsers.add_parser("scale-rds", help="Scale RDS instance memory by 25 percent.")
    scale_rds_arguments(scale_parser)

    subparsers.add_parser("list-dynamo", help="List all DynamoDB tables in the region.")

    snapshot_parser = subparsers.add_parser("snapshot-rds", help="Create a manual snapshot of an RDS instance.")
    snapshot_rds_arguments(snapshot_parser)

    return parser


def main():
    ec2 = init_client()
    rds = init_rds()
    dynamo = init_dynamo()
    parser = setup_parser()
    args = parser.parse_args()

    try:
        if args.command == "create-vpc":
            create_vpc(ec2, args)

        elif args.command == "destroy-vpc":
            destroy_vpc(ec2, args)

        elif args.command == "launch":
            if not validate_vpc(ec2, args.vpc_id):
                return
            if not validate_subnet(ec2, args.subnet_id, args.vpc_id):
                return

            ami_id = get_latest_amazon_linux_3(ec2)
            if not ami_id:
                return

            ssh_ip = args.custom_ssh_ip or get_external_ip()
            if not ssh_ip:
                return

            pem_file = create_key_pair(ec2, args.key_name)
            if not pem_file:
                return

            sg_id = create_security_group(ec2, args.vpc_id, ssh_ip, args.instance_name)
            if not sg_id:
                return

            instance_id = launch_instance(ec2, ami_id, args.subnet_id, sg_id, args.key_name, args.instance_name)
            if not instance_id:
                return

            public_ip = wait_for_instance(ec2, instance_id)
            if not public_ip:
                return

            check_ssh(public_ip)
            logging.info(f"\nDone! Connect with:")
            logging.info(f"  ssh -i {pem_file} ec2-user@{public_ip}")

        elif args.command == "create-rds":
            sg_id = create_rds_security_group(ec2, args.vpc_id, args.instance_name)
            if not sg_id:
                return

            subnet_group_name = create_subnet_group(rds, args.subnet_ids, args.instance_name)
            if not subnet_group_name:
                return

            instance_id = create_rds_instance(rds, args, sg_id, subnet_group_name)
            if not instance_id:
                return

            endpoint, port = wait_for_rds(rds, instance_id)
            if not endpoint:
                return

            logging.info(f"\nDone! Connect with DBeaver/DataGrip:")
            logging.info(f"  Host:     {endpoint}")
            logging.info(f"  Port:     {port}")
            logging.info(f"  Database: {args.db_name}")
            logging.info(f"  Username: {args.db_username}")

        elif args.command == "scale-rds":
            scale_rds(rds, args)

        elif args.command == "list-dynamo":
            list_dynamodb_tables(dynamo)

        elif args.command == "snapshot-rds":
            create_snapshot(rds, args)

    except ClientError as e:
        logging.error(f"AWS Error: {e}")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")


if __name__ == "__main__":
    main()