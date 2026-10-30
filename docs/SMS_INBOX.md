# JARVIS SMS Inbox (authorised numbers only)

JARVIS can read inbound SMS for phone numbers already owned by the Twilio account configured on the server.

## Setup

Set these environment variables in the server/deployment secret manager (never in browser storage, Android assets, Git, or chat):

- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`

Restart the JARVIS server after setting them. The existing authenticated Tools panel exposes:

- `sms_owned_numbers`: list up to 50 numbers owned by the configured account and their SMS/MMS/voice capabilities.
- `sms_inbox`: read up to 50 inbound messages for one exact E.164 number. The number is checked against the account's owned numbers before messages are returned.

## Safety and limitations

- Read-only integration: it cannot rent/buy numbers, send SMS, forward OTPs, create accounts, or automate verification.
- Only numbers owned by the configured account are accepted; public/shared disposable-number pools are not supported.
- SMS contents can contain OTPs and other sensitive data. Keep API access authenticated, restrict server logs, and do not share inbox contents.
- Provider charges, country availability, regulatory requirements and number capabilities are controlled by Twilio. No number is provisioned by this code.
- The adapter uses fixed HTTPS provider endpoints, a 10-second timeout and 1 MB response cap. Credentials remain server-side.
- Configure least-privilege provider credentials where supported and rotate them if exposed.

This is not a clone of Quackr and does not bypass platform verification policies.
