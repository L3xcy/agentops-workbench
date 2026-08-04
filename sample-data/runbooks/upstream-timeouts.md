# Upstream Dependency Timeouts

## Diagnosis

Compare upstream latency with application deployments and local resource saturation. If latency rises without a deployment or local resource change, investigate the dependency before rolling back the application.

## Circuit breaker

Confirm the circuit breaker threshold and fallback behavior. Avoid increasing timeouts without understanding queue growth and user impact.

## Evidence to collect

- dependency latency and timeout timestamps
- last application deployment
- error-rate recovery time
- circuit-breaker state
- local CPU, memory, and connection saturation
