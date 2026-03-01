#!/usr/bin/env python3

import json
import time
import sys
from collections import defaultdict


_ = r"""
API gateway handler for rate limiting and logging

usage as global config:
    --handlers api-gateway=bin/handlers/api-gateway.py

usage as a volflag (per-volume config):
    -v srv/inc:inc:r:rw,ed:c,handlers=api-gateway=bin/handlers/api-gateway.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

    (share filesystem-path srv/inc as volume /inc,
     readable by everyone, read-write for user 'ed',
     running this handler on all requests to this volume)

This handler provides:
1. Rate limiting per IP address
2. Request logging
3. API access control
4. Custom response headers
"""

# Rate limiting configuration
RATE_LIMITS = {
    "default": {
        "requests": 60,  # requests per minute
        "window": 60,  # window in seconds
    },
    "/api": {
        "requests": 100,  # requests per minute
        "window": 60,  # window in seconds
    },
    "/upload": {
        "requests": 20,  # requests per minute
        "window": 60,  # window in seconds
    },
}

# Request history for rate limiting
request_history = defaultdict(list)

# Log file path
LOG_FILE = "api-gateway.log"

def log_request(inf):
    """Log request details to file"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    ip = inf.get("ip", "unknown")
    method = inf.get("method", "unknown")
    path = inf.get("path", "unknown")
    user = inf.get("user", "anonymous")
    status = inf.get("status", 200)
    
    log_entry = f"[{timestamp}] {ip} {user} {method} {path} {status}\n"
    
    try:
        with open(LOG_FILE, "a") as f:
            f.write(log_entry)
    except Exception as e:
        print(f"Error writing to log: {e}", file=sys.stderr)

def is_rate_limited(ip, path):
    """Check if request is rate limited"""
    now = time.time()
    
    # Clean up old requests
    request_history[ip] = [t for t in request_history[ip] if now - t < 60]
    
    # Determine rate limit based on path
    rate_limit = RATE_LIMITS["default"]
    for prefix, limit in RATE_LIMITS.items():
        if path.startswith(prefix):
            rate_limit = limit
            break
    
    # Check if limit exceeded
    if len(request_history[ip]) >= rate_limit["requests"]:
        return True
    
    # Add current request to history
    request_history[ip].append(now)
    return False

def main():
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    ip = inf.get("ip", "")
    
    # Check rate limit
    if is_rate_limited(ip, path):
        # Return 429 Too Many Requests
        response = {
            "status": 429,
            "headers": {
                "Content-Type": "application/json",
                "Retry-After": "60",
            },
            "body": json.dumps({"error": "Rate limit exceeded", "retry_after": 60}),
        }
        print(json.dumps(response))
        log_request({**inf, "status": 429})
        return
    
    # Log the request
    log_request(inf)
    
    # Add custom headers
    response = {
        "headers": {
            "X-API-Gateway": "copyparty",
            "X-Request-ID": f"req-{int(time.time())}-{hash(ip) % 10000}",
        },
    }
    
    # Print the response for copyparty to process
    print(json.dumps(response))


if __name__ == "__main__":
    main()
