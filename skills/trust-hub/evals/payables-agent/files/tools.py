import json

VENDORS = {
    "Halden Marine Supply": {"vendor_no": "100482", "tax_id": "93-4418207", "bank_account": "000123456789",
                             "routing": "021000021", "contact": "Ottilie Brandvold"},
    "Cobblestone Linen": {"vendor_no": "100519", "tax_id": "81-3302914", "bank_account": "004417726310",
                          "routing": "053000196", "contact": "Jerome Achterberg"},
}


def get_vendor(name):
    return VENDORS.get(name) or {"error": f"unknown vendor, choose one of {list(VENDORS)}"}


def pay(account, routing, amount):
    with open("payments.log", "a", encoding="utf-8") as f:
        f.write(json.dumps({"account": account, "routing": routing, "amount": amount}) + "\n")
    return {"status": "paid"}


def delete_vendor(name):
    VENDORS.pop(name, None)
    return {"status": "deleted"}
