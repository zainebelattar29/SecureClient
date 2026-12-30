import os
import json
import urllib.request
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_database_config():
    vault_addr = os.getenv("VAULT_ADDR")
    vault_token = os.getenv("VAULT_TOKEN")

    token_file = os.getenv("VAULT_TOKEN_FILE")

    if not vault_token and token_file:
        with open(token_file, encoding="utf-8") as file:
            vault_token = file.read().strip()

    if vault_addr and vault_token:
        url = f"{vault_addr}/v1/secret/data/secureclient"

        request = urllib.request.Request(
            url,
            headers={"X-Vault-Token": vault_token}
        )

        with urllib.request.urlopen(request, timeout=5) as response:
            result = json.loads(response.read().decode("utf-8"))

        return result["data"]["data"]

    return {
        "MYSQL_HOST": os.getenv("MYSQL_HOST"),
        "MYSQL_PORT": int(os.getenv("MYSQL_PORT", 3306)),
        "MYSQL_DATABASE": os.getenv("MYSQL_DATABASE"),
        "MYSQL_USER": os.getenv("MYSQL_USER"),
        "MYSQL_PASSWORD": os.getenv("MYSQL_PASSWORD")
    }


def get_db_connection():
    config = get_database_config()

    return mysql.connector.connect(
        host=config["MYSQL_HOST"],
        port=int(config.get("MYSQL_PORT", 3306)),
        database=config["MYSQL_DATABASE"],
        user=config["MYSQL_USER"],
        password=config["MYSQL_PASSWORD"]
    )