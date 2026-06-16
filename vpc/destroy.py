import logging
import sys


def find_vpc_by_name(ec2, vpc_name):
    response = ec2.describe_vpcs(Filters=[{"Name": "tag:Name", "Values": [vpc_name]}])
    vpcs = response.get("Vpcs", [])
    return vpcs[0] if vpcs else None


def destroy_vpc(ec2, args):
    vpc = find_vpc_by_name(ec2, args.vpc_name)
    if not vpc:
        logging.error(f"No VPC named '{args.vpc_name}' found.")
        sys.exit(1)

    vpc_id = vpc["VpcId"]
    logging.info(f"Found VPC: {vpc_id}")

    # Detach and delete IGWs
    igws = ec2.describe_internet_gateways(
        Filters=[{"Name": "attachment.vpc-id", "Values": [vpc_id]}]
    ).get("InternetGateways", [])
    for igw in igws:
        igw_id = igw["InternetGatewayId"]
        logging.info(f"Detaching IGW {igw_id}...")
        ec2.detach_internet_gateway(InternetGatewayId=igw_id, VpcId=vpc_id)
        logging.info(f"Deleting IGW {igw_id}...")
        ec2.delete_internet_gateway(InternetGatewayId=igw_id)

    # Delete non-main route tables
    route_tables = ec2.describe_route_tables(
        Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
    ).get("RouteTables", [])
    for rt in route_tables:
        rt_id = rt["RouteTableId"]
        is_main = any(a.get("Main", False) for a in rt.get("Associations", []))
        if is_main:
            continue
        for assoc in rt.get("Associations", []):
            assoc_id = assoc.get("RouteTableAssociationId")
            if assoc_id:
                ec2.disassociate_route_table(AssociationId=assoc_id)
        ec2.delete_route_table(RouteTableId=rt_id)
        logging.info(f"Deleted route table: {rt_id}")

    # Delete subnets
    subnets = ec2.describe_subnets(
        Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
    ).get("Subnets", [])
    for subnet in subnets:
        subnet_id = subnet["SubnetId"]
        ec2.delete_subnet(SubnetId=subnet_id)
        logging.info(f"Deleted subnet: {subnet_id}")

    # Delete security groups (except default)
    sgs = ec2.describe_security_groups(
        Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
    ).get("SecurityGroups", [])
    for sg in sgs:
        if sg["GroupName"] == "default":
            continue
        ec2.delete_security_group(GroupId=sg["GroupId"])
        logging.info(f"Deleted security group: {sg['GroupId']}")

    # Delete VPC
    ec2.delete_vpc(VpcId=vpc_id)
    logging.info(f"Deleted VPC: {vpc_id}")
    logging.info("Infrastructure destroyed successfully.")