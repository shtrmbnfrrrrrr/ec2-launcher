import logging
from botocore.exceptions import ClientError

INSTANCE_CLASSES = [
    ("db.t4g.micro", 1),
    ("db.t3.small", 2),
    ("db.t3.medium", 4),
    ("db.t3.large", 8),
    ("db.r6g.large", 16),
    ("db.r6g.xlarge", 32),
    ("db.r6g.2xlarge", 64),
    ("db.r6g.4xlarge", 128),
    ("db.r6g.8xlarge", 256),
]

def get_current_instance_class(rds, instance_name):
    try:
        response = rds.describe_db_instances(DBInstanceIdentifier=instance_name)
        db = response["DBInstances"][0]
        return db["DBInstanceClass"], db["DBInstanceClass"]
    except ClientError as e:
        logging.error(f"Error fetching RDS instance: {e.response['Error']['Message']}")
        return None, None

def get_scaled_instance_class(current_class):
    classes = [c[0] for c in INSTANCE_CLASSES]
    memories = [c[1] for c in INSTANCE_CLASSES]

    if current_class not in classes:
        logging.error(f"Unknown instance class: {current_class}")
        return None, None

    idx = classes.index(current_class)
    current_memory = memories[idx]
    target_memory = current_memory * 1.25

    # Find next class that meets or exceeds target memory
    for i, (cls, mem) in enumerate(INSTANCE_CLASSES):
        if mem >= target_memory and i > idx:
            logging.info(f"Scaling from {current_class} ({current_memory}GB) to {cls} ({mem}GB) (+25%)")
            return cls, mem

    logging.error(f"No larger instance class available above {current_class}.")
    return None, None

def scale_rds(rds, args):
    current_class, _ = get_current_instance_class(rds, args.instance_name)
    if not current_class:
        return

    new_class, new_memory = get_scaled_instance_class(current_class)
    if not new_class:
        return

    try:
        rds.modify_db_instance(
            DBInstanceIdentifier=args.instance_name,
            DBInstanceClass=new_class,
            ApplyImmediately=True,
        )
        logging.info(f"RDS instance '{args.instance_name}' scaling to {new_class} ({new_memory}GB). This may take a few minutes.")
    except ClientError as e:
        logging.error(f"Scale error: {e.response['Error']['Message']}")