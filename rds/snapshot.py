import logging
from botocore.exceptions import ClientError

def create_snapshot(rds, args):
    try:
        response = rds.create_db_snapshot(
            DBSnapshotIdentifier=args.snapshot_name,
            DBInstanceIdentifier=args.instance_name,
            Tags=[{"Key": "Name", "Value": args.snapshot_name}],
        )
        snapshot = response["DBSnapshot"]
        logging.info(f"Snapshot '{snapshot['DBSnapshotIdentifier']}' creation started.")
        logging.info(f"Status: {snapshot['Status']}")

        logging.info("Waiting for snapshot to complete...")
        waiter = rds.get_waiter("db_snapshot_completed")
        waiter.wait(DBSnapshotIdentifier=args.snapshot_name)
        logging.info(f"Snapshot '{args.snapshot_name}' completed successfully.")
    except ClientError as e:
        logging.error(f"Snapshot error: {e.response['Error']['Message']}")