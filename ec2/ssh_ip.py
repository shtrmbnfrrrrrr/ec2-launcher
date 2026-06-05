import logging
import urllib.request

def get_external_ip():
    try:
        ip = urllib.request.urlopen("https://checkip.amazonaws.com").read().decode().strip()
        logging.info(f"Detected external IP: {ip}")
        return f"{ip}/32"
    except Exception as e:
        logging.error(f"Could not determine external IP: {e}")
        return None