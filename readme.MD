# ec2-launcher

A CLI tool to launch a fully configured EC2 instance on AWS using boto3 and argparse. It validates your VPC and subnet, finds the latest Amazon Linux 3 AMI automatically, creates a key pair, sets up a security group with SSH access, launches the instance, and verifies SSH connectivity.

## Requirements

- Python 3.10+
- AWS account with programmatic access

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
poetry install
```

Create a `.env` file in the root:

```env
aws_access_key_id=YOUR_KEY
aws_secret_access_key=YOUR_SECRET
aws_session_token=YOUR_TOKEN
aws_region_name=us-east-1
```

## Usage

### Launch an EC2 instance

```bash
python main.py launch --vpc-id vpc-xxxxxxxx --subnet-id subnet-xxxxxxxx --key-name my-key --instance-name my-ec2
```

With a custom SSH IP instead of auto-detection:

```bash
python main.py launch --vpc-id vpc-xxxxxxxx --subnet-id subnet-xxxxxxxx --key-name my-key --instance-name my-ec2 --custom-ssh-ip 203.0.113.0/32
```

### SSH into the instance

After a successful launch the script prints the exact command to connect:

```bash
ssh -i my-key.pem ec2-user@YOUR_PUBLIC_IP
```

## What the script does

1. Validates the VPC ID and subnet ID against AWS
2. Finds the latest Amazon Linux 3 AMI dynamically
3. Detects your external IP automatically for SSH access (or uses `--custom-ssh-ip`)
4. Creates a key pair and saves it as a `.pem` file with `0400` permissions
5. Creates a security group allowing SSH only from your IP
6. Launches a `t2.micro` instance with a public IP
7. Waits for the instance to reach running state
8. Uses sockets to verify port 22 is open and SSH is ready
9. Prints the SSH command to connect

## Notes

- Use a public subnet with auto-assign public IPv4 enabled
- The `.pem` file is saved in the project root
- All AWS errors are handled gracefully with clear error messages
