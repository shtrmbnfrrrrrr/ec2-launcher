import ipaddress
import argparse


def validate_cidr(cidr):
    try:
        network = ipaddress.IPv4Network(cidr, strict=False)
        return str(network)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Invalid CIDR block '{cidr}': {exc}")


def validate_subnet_count(value):
    try:
        n = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"Subnet count must be an integer, got '{value}'.")
    if n < 1:
        raise argparse.ArgumentTypeError("Subnet count must be at least 1.")
    if n > 200:
        raise argparse.ArgumentTypeError("Subnet count cannot exceed 200.")
    return n


def create_vpc_arguments(parser):
    parser.add_argument("--vpc-name", required=True, help="Name tag for the VPC.")
    parser.add_argument("--vpc-cidr", required=True, type=validate_cidr, help="CIDR block for the VPC (e.g. 10.0.0.0/16).")
    parser.add_argument("--public-subnet-count", default=1, type=validate_subnet_count, metavar="N", help="Number of public subnets (max 200, default 1).")
    parser.add_argument("--private-subnet-count", default=1, type=validate_subnet_count, metavar="N", help="Number of private subnets (max 200, default 1).")
    return parser


def destroy_vpc_arguments(parser):
    parser.add_argument("--vpc-name", required=True, help="Name tag of the VPC to destroy.")
    return parser


def launch_arguments(parser):
    parser.add_argument("--vpc-id", required=True, help="VPC ID to launch the instance in.")
    parser.add_argument("--subnet-id", required=True, help="Subnet ID to launch the instance in.")
    parser.add_argument("--key-name", required=True, help="Name for the generated key pair.")
    parser.add_argument("--instance-name", required=True, help="Name tag for the EC2 instance.")
    parser.add_argument("--custom-ssh-ip", default=None, help="Custom IP for SSH access (e.g. 203.0.113.0/32). Auto-detected if omitted.")
    return parser


def create_rds_arguments(parser):
    parser.add_argument("--vpc-id", required=True, help="VPC ID to create RDS in.")
    parser.add_argument("--subnet-ids", required=True, nargs="+", help="At least 2 subnet IDs in different AZs.")
    parser.add_argument("--db-name", required=True, help="Database name.")
    parser.add_argument("--db-username", required=True, help="Master username.")
    parser.add_argument("--db-password", required=True, help="Master password.")
    parser.add_argument("--instance-name", required=True, help="RDS instance identifier.")
    parser.add_argument("--memory", type=int, required=True, help="Memory in GB (2, 4, 8, 16, 32, 64, 128, 256).")
    return parser

def scale_rds_arguments(parser):
    parser.add_argument("--instance-name", required=True, help="RDS instance identifier to scale.")
    return parser

def list_dynamo_arguments(parser):
    pass

def snapshot_rds_arguments(parser):
    parser.add_argument("--instance-name", required=True, help="RDS instance identifier to snapshot.")
    parser.add_argument("--snapshot-name", required=True, help="Name for the snapshot.")
    return parser