#!/usr/bin/env python3
import requests
import json
import base64
from websocket import create_connection

# --- Configuration ---
USERNAME = ""  # Replace with your CozyTouch email
PASSWORD = ""  # Replace with your CozyTouch password

# API Endpoints
TOKEN_URL = "https://apis.groupe-atlantic.com/token"
JWT_URL = "https://apis.groupe-atlantic.com/magellan/accounts/jwt"
LOGIN_URL = "https://ha110-1.overkiz.com/enduser-mobile-web/enduserAPI/login"
SETUP_URL = "https://ha110-1.overkiz.com/enduser-mobile-web/enduserAPI/setup"


def get_access_token():
    """Step 1: Get an access token from the Atlantic Group API."""
    auth_header = "Basic Q3RfMUpWeVRtSUxYOEllZkE3YVVOQmpGblpVYToyRWNORHpfZHkzNDJVSnFvMlo3cFNKTnZVdjBh"

    payload = {
        "grant_type": "password",
        "username": f"GA-PRIVATEPERSON/{USERNAME}",
        "password": PASSWORD,
    }

    headers = {
        "Authorization": auth_header,
        "Content-Type": "application/x-www-form-urlencoded",
    }

    print("Step 1: Requesting access token...")
    try:
        response = requests.post(TOKEN_URL, data=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
        print(f"Access Token Response: {json.dumps(data, indent=2)}")
        return data["access_token"]
    except requests.exceptions.RequestException as e:
        print(
            f"Failed to get access token: {e.response.text if hasattr(e, 'response') else str(e)}"
        )
        exit(1)


def get_jwt_token(access_token):
    """Step 2: Get a JWT token using the access token."""
    headers = {"Authorization": f"Bearer {access_token}"}

    print("Step 2: Requesting JWT token...")
    try:
        response = requests.get(JWT_URL, headers=headers)
        response.raise_for_status()
        jwt_token = response.text.strip('"')
        print(f"JWT Token: {jwt_token}")
        return jwt_token
    except requests.exceptions.RequestException as e:
        print(
            f"Failed to get JWT token: {e.response.text if hasattr(e, 'response') else str(e)}"
        )
        exit(1)


def login(jwt_token):
    """Step 3: Log in to the Overkiz API using the JWT token."""
    payload = {"jwt": jwt_token}

    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
    }

    print("Step 3: Logging in to Overkiz API...")
    try:
        response = requests.post(LOGIN_URL, data=payload, headers=headers)
        print(f"Login Response Status: {response.status_code}")
        print(f"Login Response Headers: {response.headers}")
        print(f"Login Response Content: {response.text}")
        response.raise_for_status()
        return response.cookies
    except requests.exceptions.RequestException as e:
        print(f"Login failed: {e.response.text if hasattr(e, 'response') else str(e)}")
        exit(1)


def get_setup(cookies):
    """Step 4: Fetch setup information."""
    headers = {
        "Accept": "application/json",
        "Host": "ha110-1.overkiz.com",
        "Connection": "keep-alive",
    }

    print("Step 4: Fetching setup information...")
    try:
        response = requests.get(SETUP_URL, headers=headers, cookies=cookies)
        print(f"Setup Response Status: {response.status_code}")
        print(f"Setup Response Headers: {response.headers}")
        print(f"Setup Response Content: {response.text}")

        if response.status_code != 200:
            print(f"Failed to fetch setup: HTTP {response.status_code}")
            exit(1)

        try:
            setups = response.json()
            print(f"Setup JSON Response: {json.dumps(setups, indent=2)}")

            if isinstance(setups, list) and len(setups) > 0:
                setup_id = setups[0].get("setupId")
            elif isinstance(setups, dict):
                setup_id = setups.get("setupId")
            else:
                print("No setupId found in the response.")
                exit(1)

            if setup_id:
                print(f"Setup ID: {setup_id}")
                return setup_id
            else:
                print("No setupId found in the response.")
                exit(1)
        except json.JSONDecodeError:
            print("Failed to decode setup response as JSON.")
            exit(1)
    except requests.exceptions.RequestException as e:
        print(
            f"Failed to fetch setup: {e.response.text if hasattr(e, 'response') else str(e)}"
        )
        exit(1)


def main():
    """Main function to run the authentication and discovery."""
    access_token = get_access_token()
    jwt_token = get_jwt_token(access_token)
    cookies = login(jwt_token)
    setup_id = get_setup(cookies)


if __name__ == "__main__":
    main()
