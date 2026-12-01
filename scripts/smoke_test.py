#!/usr/bin/env python3
"""Checks that a fresh deployment answers, using the outputs file `cdk deploy` writes.

The public posting list is the cheapest route that touches API Gateway, a Lambda
function and DynamoDB together, and it needs no sign in. A deployment that fails
here has broken one of the three.

Usage: python scripts/smoke_test.py outputs.json
"""
import json
import sys
import urllib.error
import urllib.request


def main(path: str) -> int:
    with open(path, encoding="utf-8") as handle:
        outputs = json.load(handle)

    api_url = None
    for stack_outputs in outputs.values():
        if "ApiUrl" in stack_outputs:
            api_url = stack_outputs["ApiUrl"]
    if not api_url:
        print("No ApiUrl in the deployment outputs.")
        return 1

    url = api_url.rstrip("/") + "/jobs"
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
    except urllib.error.URLError as error:
        print(f"GET {url} failed: {error.reason}")
        return 1

    print(f"GET {url} answered {status}")
    return 0 if status == 200 else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
