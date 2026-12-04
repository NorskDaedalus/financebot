import os
import json

print("signal_contacts:", os.getenv("SIGNAL_NUMBDER"))

server_ip = os.getenv("SERVER_IP","localhost")

SIGNAL = {
    "phone_number":os.getenv("SIGNAL_NUMBER"),
    "service_address":f"{server_ip}:{os.getenv("SIGNAL_SERVICE_PORT","8080")}",
    "finance_groups":[f"group.{os.getenv('SIGNAL_GROUP_ID')}"],
    "contacts":json.loads(os.getenv("SIGNAL_CONTACTS"))
}

PSQL = {
    "pg_user":os.getenv("PG_USER","financebot"),
    "pg_password":os.getenv("PG_PASSWORD"),
    "db":os.getenv("DATABASE","finances"),
    "server_ip_address": server_ip
}

FUNDS = {
    "unsorted_fund" : "discretionary",
    "unsorted_tithe" : "church",
    "taxfee_fund" : "taxes and fees"
}
