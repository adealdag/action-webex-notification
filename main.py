import os
import requests
import json
import sys


def log_info(message):
    """Log an info message for GitHub Actions"""
    print(f"::notice::{message}")


def log_error(message):
    """Log an error message for GitHub Actions"""
    print(f"::error::{message}", file=sys.stderr)


def log_warning(message):
    """Log a warning message for GitHub Actions"""
    print(f"::warning::{message}")


def validate_inputs(webex_token, room_id, text_msg, markdown_msg):
    """
    Validate required inputs and ensure at least one message format is provided.

    Returns:
        tuple: (is_valid, error_message)
    """
    if not webex_token or webex_token.strip() == "":
        return False, "Webex token is required but was not provided or is empty"

    if not room_id or room_id.strip() == "":
        return False, "Room ID is required but was not provided or is empty"

    # At least one message format must be provided
    if (not text_msg or text_msg.strip() == "") and (not markdown_msg or markdown_msg.strip() == ""):
        return False, "At least one of textMsg or markdownMsg must be provided"

    # Validate message length (Webex limit is 7439 bytes)
    if text_msg and len(text_msg.encode('utf-8')) > 7439:
        return False, f"Text message exceeds maximum length of 7439 bytes (current: {len(text_msg.encode('utf-8'))} bytes)"

    if markdown_msg and len(markdown_msg.encode('utf-8')) > 7439:
        return False, f"Markdown message exceeds maximum length of 7439 bytes (current: {len(markdown_msg.encode('utf-8'))} bytes)"

    return True, None


def main():
    log_info("Starting Webex notification action")

    # Get inputs from environment variables
    try:
        webex_token = os.environ.get("INPUT_WEBEXTOKEN", "")
        room_id = os.environ.get("INPUT_ROOMID", "")
        text_msg = os.environ.get("INPUT_TEXTMSG", "")
        markdown_msg = os.environ.get("INPUT_MARKDOWNMSG", "")
    except Exception as e:
        log_error(f"Failed to read input environment variables: {str(e)}")
        sys.exit(1)

    # Validate inputs
    log_info("Validating inputs")
    is_valid, error_message = validate_inputs(webex_token, room_id, text_msg, markdown_msg)
    if not is_valid:
        log_error(f"Input validation failed: {error_message}")
        sys.exit(1)

    log_info(f"Inputs validated successfully. Room ID: {room_id}")

    # Build payload
    api_payload = {
        "roomId": room_id,
        "text": text_msg,
        "markdown": markdown_msg
    }

    # Send notification
    log_info("Sending message to Webex")
    api_headers = {
        'Authorization': 'Bearer ' + webex_token,
        'Content-Type': 'application/json'
    }

    try:
        resp = requests.post(
            "https://webexapis.com/v1/messages",
            data=json.dumps(api_payload),
            headers=api_headers,
            timeout=30
        )

        # Check response status
        if resp.status_code != 200:
            log_error(f"Webex API returned non-200 status code: {resp.status_code}")
            try:
                error_details = resp.json()
                log_error(f"Error details: {json.dumps(error_details, indent=2)}")
            except Exception:
                log_error(f"Response body: {resp.text}")
            sys.exit(1)

        # Parse response
        try:
            response_data = resp.json()
            msg_id = response_data.get('id')

            if not msg_id:
                log_error("Response does not contain a message ID")
                log_error(f"Response: {json.dumps(response_data, indent=2)}")
                sys.exit(1)

            log_info(f"Message sent successfully. Message ID: {msg_id}")
            print(f"::set-output name=msgId::{msg_id}")

        except json.JSONDecodeError as e:
            log_error(f"Failed to parse JSON response: {str(e)}")
            log_error(f"Response text: {resp.text}")
            sys.exit(1)

    except requests.exceptions.Timeout:
        log_error("Request to Webex API timed out after 30 seconds")
        sys.exit(1)
    except requests.exceptions.ConnectionError as e:
        log_error(f"Connection error while contacting Webex API: {str(e)}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        log_error(f"Request failed: {str(e)}")
        sys.exit(1)
    except Exception as e:
        log_error(f"Unexpected error: {str(e)}")
        sys.exit(1)

    log_info("Webex notification action completed successfully")


if __name__ == "__main__":
    main()
