import logging
from botocore.exceptions import ClientError

def list_dynamodb_tables(dynamo):
    try:
        tables = []
        response = dynamo.list_tables()
        tables.extend(response.get("TableNames", []))

        while "LastEvaluatedTableName" in response:
            response = dynamo.list_tables(ExclusiveStartTableName=response["LastEvaluatedTableName"])
            tables.extend(response.get("TableNames", []))

        if not tables:
            logging.info("No DynamoDB tables found in this region.")
        else:
            logging.info(f"DynamoDB tables ({len(tables)}):")
            for table in tables:
                logging.info(f"  - {table}")
        return tables
    except ClientError as e:
        logging.error(f"DynamoDB error: {e.response['Error']['Message']}")
        return []