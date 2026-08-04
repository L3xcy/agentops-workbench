# Database Connection Failures

## Connection refused

A connection-refused error means the network destination actively rejected the connection. Verify the resolved hostname and port against the database listener configuration. Compare application environment variables with recent infrastructure and configuration changes.

## Safe response

Do not repeatedly restart the application before checking its configured endpoint. Confirm the listener from a trusted diagnostic location, correct the configuration mismatch, and deploy through the normal reviewed process.

## Evidence to collect

- application database target
- database listener port
- deployment timestamp and version
- recent configuration diffs
- first error timestamp
