import logging
import ipaddress
import sys


def derive_subnet_cidrs(vpc_cidr, public_count, private_count):
    vpc_network = ipaddress.IPv4Network(vpc_cidr, strict=False)
    total_needed = public_count + private_count

    for prefix in range(24, 29):
        subnets = list(vpc_network.subnets(new_prefix=prefix))
        available = subnets[1:]
        if len(available) >= total_needed:
            public_cidrs = [str(available[i]) for i in range(public_count)]
            private_cidrs = [str(available[public_count + i]) for i in range(private_count)]
            return public_cidrs, private_cidrs

    logging.error(
        f"VPC CIDR {vpc_cidr} is too small to fit {total_needed} subnets. "
        "Use a larger VPC CIDR (e.g. 10.0.0.0/8)."
    )
    sys.exit(1)


def get_availability_zones(ec2):
    response = ec2.describe_availability_zones(Filters=[{"Name": "state", "Values": ["available"]}])
    return [az["ZoneName"] for az in response["AvailabilityZones"]]


def create_vpc(ec2, args):
    public_count = args.public_subnet_count
    private_count = args.private_subnet_count

    public_cidrs, private_cidrs = derive_subnet_cidrs(
        args.vpc_cidr, public_count, private_count
    )

    # Get available AZs
    azs = get_availability_zones(ec2)
    logging.info(f"Available AZs: {', '.join(azs)}")

    # VPC
    logging.info(f"Creating VPC ({args.vpc_cidr})...")
    vpc = ec2.create_vpc(CidrBlock=args.vpc_cidr)
    vpc_id = vpc["Vpc"]["VpcId"]
    ec2.create_tags(Resources=[vpc_id], Tags=[{"Key": "Name", "Value": args.vpc_name}])
    ec2.modify_vpc_attribute(VpcId=vpc_id, EnableDnsHostnames={"Value": True})
    ec2.modify_vpc_attribute(VpcId=vpc_id, EnableDnsSupport={"Value": True})
    logging.info(f"VPC created: {vpc_id}")

    # Internet Gateway
    logging.info("Creating Internet Gateway...")
    igw = ec2.create_internet_gateway()
    igw_id = igw["InternetGateway"]["InternetGatewayId"]
    ec2.create_tags(Resources=[igw_id], Tags=[{"Key": "Name", "Value": f"{args.vpc_name}-igw"}])
    ec2.attach_internet_gateway(InternetGatewayId=igw_id, VpcId=vpc_id)
    logging.info(f"IGW created and attached: {igw_id}")

    # Public subnets — spread across AZs
    public_subnet_ids = []
    for i, cidr in enumerate(public_cidrs, start=1):
        az = azs[i % len(azs)]
        logging.info(f"Creating public subnet {i}/{public_count} ({cidr}) in {az}...")
        subnet = ec2.create_subnet(VpcId=vpc_id, CidrBlock=cidr, AvailabilityZone=az)
        subnet_id = subnet["Subnet"]["SubnetId"]
        ec2.create_tags(Resources=[subnet_id], Tags=[{"Key": "Name", "Value": f"{args.vpc_name}-public-subnet-{i}"}])
        ec2.modify_subnet_attribute(SubnetId=subnet_id, MapPublicIpOnLaunch={"Value": True})

        rt = ec2.create_route_table(VpcId=vpc_id)
        rt_id = rt["RouteTable"]["RouteTableId"]
        ec2.create_tags(Resources=[rt_id], Tags=[{"Key": "Name", "Value": f"{args.vpc_name}-public-rt-{i}"}])
        ec2.create_route(RouteTableId=rt_id, DestinationCidrBlock="0.0.0.0/0", GatewayId=igw_id)
        ec2.associate_route_table(RouteTableId=rt_id, SubnetId=subnet_id)

        public_subnet_ids.append(subnet_id)
        logging.info(f"Public subnet {i} created: {subnet_id} (rt: {rt_id})")

    # Private subnets — spread across AZs
    private_subnet_ids = []
    for i, cidr in enumerate(private_cidrs, start=1):
        az = azs[i % len(azs)]
        logging.info(f"Creating private subnet {i}/{private_count} ({cidr}) in {az}...")
        subnet = ec2.create_subnet(VpcId=vpc_id, CidrBlock=cidr, AvailabilityZone=az)
        subnet_id = subnet["Subnet"]["SubnetId"]
        ec2.create_tags(Resources=[subnet_id], Tags=[{"Key": "Name", "Value": f"{args.vpc_name}-private-subnet-{i}"}])

        rt = ec2.create_route_table(VpcId=vpc_id)
        rt_id = rt["RouteTable"]["RouteTableId"]
        ec2.create_tags(Resources=[rt_id], Tags=[{"Key": "Name", "Value": f"{args.vpc_name}-private-rt-{i}"}])
        ec2.associate_route_table(RouteTableId=rt_id, SubnetId=subnet_id)

        private_subnet_ids.append(subnet_id)
        logging.info(f"Private subnet {i} created: {subnet_id} (rt: {rt_id})")

    # Summary
    logging.info("\nDone! Infrastructure summary:")
    logging.info(f"  VPC:              {vpc_id}")
    logging.info(f"  IGW:              {igw_id}")
    logging.info(f"  Public subnets  ({public_count}): {', '.join(public_subnet_ids)}")
    logging.info(f"  Private subnets ({private_count}): {', '.join(private_subnet_ids)}")