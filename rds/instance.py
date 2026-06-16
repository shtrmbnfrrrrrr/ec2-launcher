import logging
from botocore.exceptions import ClientError


def get_instance_class(memory_gb):
    memory_map = {
        2: "db.t4g.micro",
        4: "db.t3.medium",
        8: "db.t3.large",
        16: "db.r6g.large",
        32: "db.r6g.xlarge",
        64: "db.r6g.2xlarge",
        128: "db.r6g.4xlarge",
        256: "db.r6g.8xlarge",
    }

    if memory_gb in memory_map:
        return memory_map[memory_gb]

    for key in sorted(memory_map.keys()):
        if key >= memory_gb:
            logging.info(f"{memory_gb}GB not available. Using next available: {key}GB ({memory_map[key]})")
            return memory_map[key]

    logging.error(f"{memory_gb}GB exceeds maximum available (256GB).")
    return None


def create_rds_instance(rds, args, sg_id, subnet_group_name):
    instance_class = get_instance_class(args.memory)
    if not instance_class:
        return None

    try:
        response = rds.create_db_instance(
            DBInstanceIdentifier=args.instance_name,
            DBInstanceClass=instance_class,
            Engine="mysql",
            EngineVersion="8.0",
            MasterUsername=args.db_username,
            MasterUserPassword=args.db_password,
            DBName=args.db_name,
            AllocatedStorage=100,
            StorageType="gp2",
            VpcSecurityGroupIds=[sg_id],
            DBSubnetGroupName=subnet_group_name,
            PubliclyAccessible=True,
            MultiAZ=False,
            BackupRetentionPeriod=7,
            AutoMinorVersionUpgrade=True,
            DeletionProtection=False,
            Tags=[{"Key": "Name", "Value": args.instance_name}],
        )
        db = response["DBInstance"]
        logging.info(f"RDS instance creating: {db['DBInstanceIdentifier']} ({instance_class} - {args.memory}GB)")
        return db["DBInstanceIdentifier"]
    except ClientError as e:
        logging.error(f"RDS instance error: {e.response['Error']['Message']}")
        return None


def wait_for_rds(rds, instance_id):
    logging.info("Waiting for RDS instance to become available (this takes ~5-10 minutes)...")
    try:
        waiter = rds.get_waiter("db_instance_available")
        waiter.wait(DBInstanceIdentifier=instance_id)

        response = rds.describe_db_instances(DBInstanceIdentifier=instance_id)
        db = response["DBInstances"][0]
        endpoint = db["Endpoint"]["Address"]
        port = db["Endpoint"]["Port"]

        logging.info(f"RDS is available!")
        logging.info(f"Endpoint: {endpoint}")
        logging.info(f"Port:     {port}")
        return endpoint, port
    except ClientError as e:
        logging.error(f"Error waiting for RDS: {e.response['Error']['Message']}")
        return None, None