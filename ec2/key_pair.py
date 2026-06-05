import os
import logging
from botocore.exceptions import ClientError

def create_key_pair(ec2, key_name):
    try:
        response = ec2.create_key_pair(KeyName=key_name)
        pem_filename = f"{key_name}.pem"
        with open(pem_filename, "w") as f:
            f.write(response["KeyMaterial"])
        os.chmod(pem_filename, 0o400)
        logging.info(f"Key pair saved: {pem_filename} (permissions: 0400)")
        return pem_filename
    except ClientError as e:
        logging.error(f"Key pair error: {e.response['Error']['Message']}")
        return None