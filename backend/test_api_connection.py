
import requests
import json

url = "http://127.0.0.1:5000/upload_bulk"
payload = {
    "records": [
        {"Year": 2023, "Service_Type": "Emergency", "Payer": "BPJS", "Amount": 1000000}
    ]
}

try:
    print(f"Testing connectivity to {url}...")
    response = requests.post(url, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"TEST FAILED: {e}")
