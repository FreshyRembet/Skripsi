import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from server import fetch_summary_for_prompt
import json

def debug_summary():
    summary = fetch_summary_for_prompt(None)
    print("Summary for None:")
    print(json.dumps(summary, indent=2))
    
    summary_2022 = fetch_summary_for_prompt({"year": [2022]})
    print("\nSummary for 2022:")
    print(json.dumps(summary_2022, indent=2))

if __name__ == "__main__":
    debug_summary()
