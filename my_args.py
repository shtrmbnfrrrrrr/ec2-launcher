from os import getenv

def launch_arguments(parser):
    parser.add_argument("--vpc-id", required=True, help="VPC ID to launch the instance in.")
    parser.add_argument("--subnet-id", required=True, help="Subnet ID to launch the instance in.")
    parser.add_argument("--key-name", required=True, help="Name for the generated key pair.")
    parser.add_argument("--instance-name", required=True, help="Name tag for the EC2 instance.")
    parser.add_argument("--custom-ssh-ip", default=None, help="Custom IP for SSH access (e.g. 203.0.113.0/32). Auto-detected if omitted.")
    return parser