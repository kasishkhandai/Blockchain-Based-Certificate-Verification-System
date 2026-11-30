
import os
import json
from dotenv import load_dotenv
from web3 import Web3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)

RPC_URL = os.getenv("SEPOLIA_RPC_URL")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS")
PRIVATE_KEY = os.getenv("OWNER_PRIVATE_KEY")

if not RPC_URL or not CONTRACT_ADDRESS or not PRIVATE_KEY:
    raise ValueError("Check SEPOLIA_RPC_URL, CONTRACT_ADDRESS and OWNER_PRIVATE_KEY in .env")

w3 = Web3(Web3.HTTPProvider(
    RPC_URL,
    request_kwargs={"timeout": 30}
))

if not w3.is_connected():
    raise ConnectionError("Could not connect to Sepolia")

if w3.eth.chain_id != 11155111:
    raise ConnectionError("Please connect to Sepolia Testnet")

with open(os.path.join(BASE_DIR, "contract_abi.json"), "r") as f:
    abi_data = json.load(f)

abi = abi_data["abi"] if isinstance(abi_data, dict) else abi_data

contract_address = Web3.to_checksum_address(CONTRACT_ADDRESS)

contract = w3.eth.contract(
    address=contract_address,
    abi=abi
)

if not w3.eth.get_code(contract_address):
    raise Exception("Smart contract not found")

account = w3.eth.account.from_key(PRIVATE_KEY)
owner = contract.functions.owner().call()

if account.address.lower() != owner.lower():
    raise ValueError("MetaMask account does not match contract owner")

print("Sepolia connected!")
print("Contract connected!")
print("Owner account verified:", account.address)


def register_on_chain(certificate_id, file_hash):
    hash_bytes = bytes.fromhex(file_hash)

    
def register_on_chain(certificate_id, file_hash):
    hash_bytes = bytes.fromhex(file_hash)

    transaction = contract.functions.registerCertificate(
        certificate_id,
        hash_bytes
    ).build_transaction({
        "from": account.address,
        "nonce": w3.eth.get_transaction_count(account.address, "pending"),
        "chainId": 11155111,
        "gas": contract.functions.registerCertificate(
    certificate_id, hash_bytes
).estimate_gas({"from": account.address}) + 50000,
        "gasPrice": w3.eth.gas_price
    })

    signed_tx = w3.eth.account.sign_transaction(
        transaction,
        PRIVATE_KEY
    )

    tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    if receipt.status != 1:
        raise Exception(
            f"Transaction reverted. "
            f"Transaction hash: {tx_hash.hex()}"
        )

    return tx_hash.hex()



def verify_on_chain(certificate_id, file_hash):
    hash_bytes = bytes.fromhex(file_hash)

    return contract.functions.verifyCertificate(
        certificate_id,
        hash_bytes
    ).call()
