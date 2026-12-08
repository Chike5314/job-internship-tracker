#!/usr/bin/env python3
"""Checks that a deployed API answers on its critical paths.

Three requests, none of which needs a signed in user or writes anything:

1. GET /jobs answers 200 with a JSON body. The public posting list touches API
   Gateway, a Lambda function and DynamoDB together, so a broken deployment of
   any of the three fails here.
2. GET /jobs/mine without a token answers 401. The Cognito authorizer is in
   front of the private routes.
3. GET /jobs/<an id that does not exist> answers 404. The router reaches the
   handler and the handler reports a missing posting through the error contract.

Usage:
  python scripts/smoke_test.py outputs.json     the file `cdk deploy --outputs-file` writes
  python scripts/smoke_test.py https://...      the API base URL itself
"""
import json
import sys
import urllib.error
import urllib.request

MISSING_ID = "smoke-test-no-such-posting"


def api_url_from(argument: str) -> str | None:
    if argument.startswith("https://"):
        return argument
    with open(argument, encoding="utf-8") as handle:
        outputs = json.load(handle)
    for stack_outputs in outputs.values():
        if "ApiUrl" in stack_outputs:
            return stack_outputs["ApiUrl"]
    return None


def get(url: str) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def check(name: str, url: str, expected: int, wants_json: bool = False) -> bool:
    try:
        status, body = get(url)
    except urllib.error.URLError as error:
        print(f"FAIL  {name}: GET {url} did not answer ({error.reason})")
        return False
    passed = status == expected
    if passed and wants_json:
        try:
            json.loads(body)
        except ValueError:
            passed = False
            print(f"FAIL  {name}: GET {url} answered {status} but the body is not JSON")
            return False
    print(f"{'PASS' if passed else 'FAIL'}  {name}: GET {url} answered {status}, expected {expected}")
    return passed


def main(argument: str) -> int:
    api_url = api_url_from(argument)
    if not api_url:
        print("No ApiUrl in the deployment outputs.")
        return 1
    base = api_url.rstrip("/")
    results = [
        check("public posting list", f"{base}/jobs", 200, wants_json=True),
        check("private route needs a token", f"{base}/jobs/mine", 401),
        check("missing posting is a 404", f"{base}/jobs/{MISSING_ID}", 404),
    ]
    print(f"{sum(results)} of {len(results)} smoke checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
