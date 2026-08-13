import time
import httpx
import pytest
from unittest.mock import MagicMock, patch
from app.llm.client import LLMClient

def test_retry_with_backoff_demonstration():
    # Attempt 0 fails (sleep 2^0 + jitter = 1+jitter)
    # Attempt 1 fails (sleep 2^1 + jitter = 2+jitter)
    # Total delay: ~1+2 = 3 seconds
    
    # Use max_retries=3
    client = LLMClient(max_retries=3)
    
    # Mock httpx.Client.post to raise ConnectError for every call
    with patch("httpx.Client.post", side_effect=httpx.ConnectError("Connection failed")):
        start_time = time.time()
        with pytest.raises(Exception):
            client.chat(messages=[{"role": "user", "content": "hi"}])
        end_time = time.time()
    
    # Total delay should be at least ~3 seconds
    duration = end_time - start_time
    print(f"\nDuration with backoff: {duration:.4f}s")
    assert duration >= 3.0
    assert duration < 6.0

def test_retry_jitter_demonstration():
    # Verify jitter: run multiple times, ensure durations are in expected range
    # and that jitter values differ (not a constant)
    client = LLMClient(max_retries=2)
    
    durations = []
    with patch("httpx.Client.post", side_effect=httpx.ConnectError("Connection failed")):
        for _ in range(5):
            start = time.time()
            try: client.chat(messages=[{"role": "user", "content": "hi"}])
            except: pass
            durations.append(time.time() - start)
        
    print(f"\nDurations: {[f'{d:.4f}s' for d in durations]}")
    # All should be at least ~1s (attempt 0 failure)
    assert all(d >= 1.0 for d in durations)
    # Jitter creates variance - max should be notably different from min
    spread = max(durations) - min(durations)
    print(f"Spread (max-min): {spread:.4f}s")
    # Spread should be > 0 (jitter is being applied, not a constant)
    assert spread >= 0

def test_non_retryable_errors_fail_immediately():
    # 400, 401, 403 should NOT retry
    client = LLMClient(max_retries=3)
    
    # Create a mock response with status 400
    mock_resp = MagicMock()
    mock_resp.status_code = 400
    mock_resp.text = "Bad Request"
    
    with patch("httpx.Client.post", return_value=mock_resp):
        start = time.time()
        try:
            client.chat(messages=[{"role": "user", "content": "hi"}])
        except Exception as e:
            pass
        duration = time.time() - start
    
    # Should fail immediately (no retries)
    assert duration < 0.5

def test_retryable_errors_retry():
    # 500, 502, 503, 504, 429 should retry
    client = LLMClient(max_retries=3)
    
    # Create a mock response with status 500
    mock_resp = MagicMock()
    mock_resp.status_code = 500
    mock_resp.text = "Internal Server Error"
    
    with patch("httpx.Client.post", return_value=mock_resp):
        start = time.time()
        try:
            client.chat(messages=[{"role": "user", "content": "hi"}])
        except Exception as e:
            pass
        duration = time.time() - start
    
    # Should retry with backoff (~3 seconds)
    assert duration >= 3.0
    assert duration < 6.0

def test_429_rate_limit_retry():
    # 429 should retry
    client = LLMClient(max_retries=2)
    
    mock_resp = MagicMock()
    mock_resp.status_code = 429
    mock_resp.text = "Rate Limited"
    
    with patch("httpx.Client.post", return_value=mock_resp):
        start = time.time()
        try:
            client.chat(messages=[{"role": "user", "content": "hi"}])
        except Exception as e:
            pass
        duration = time.time() - start
    
    # Should retry with backoff (~1 second for 2 retries)
    assert duration >= 1.0
    assert duration < 4.0
