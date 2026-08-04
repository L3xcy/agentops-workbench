# Database Connection Pool Exhaustion

## Symptoms

Pool exhaustion commonly appears as connection-acquire timeouts, waiting request growth, and intermittent HTTP 503 responses. Correlate pool usage with request rate and database latency.

## Diagnosis

Check active, idle, and waiting connections. Compare configured pool size with current concurrency. Confirm connections are returned correctly before increasing the pool, because a larger pool can overload the database.

## Safe response

Reduce excess traffic if possible, identify leaked or slow queries, and adjust pool sizing only after capacity review. Validate recovery using request latency and waiting-connection metrics.
