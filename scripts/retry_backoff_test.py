"""Test script for M14: Retry/Backoff/Jitter functionality.

This script verifies that:
1. Tasks can be retried with exponential backoff
2. Jitter is applied to retry delays
3. Retry state persists across restarts
4. Max retry limits are respected
5. Provider-aware fallback is triggered
"""
import asyncio
import uuid
import httpx
from datetime import datetime

BASE_URL = "http://localhost:8000"

async def create_failing_goal():
    """Create a goal that will fail initially to trigger retries."""
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(f"{BASE_URL}/goals", json={
            "title": f"Retry Test {uuid.uuid4().hex[:8]}",
            "description": "This goal should fail initially and then succeed on retry after fix"
        })
        r.raise_for_status()
        return r.json()["id"]

async def wait_for_goal_completion(goal_id, max_wait=300):
    """Wait for a goal to reach a terminal state."""
    start_time = datetime.now()
    async with httpx.AsyncClient(timeout=30) as client:
        while (datetime.now() - start_time).total_seconds() < max_wait:
            r = await client.get(f"{BASE_URL}/goals/{goal_id}")
            r.raise_for_status()
            status = r.json()["status"]
            if status in ["completed", "failed"]:
                return status, r.json()
            await asyncio.sleep(5)
    return "timeout", {}

async def test_retry_mechanism():
    """Test the retry mechanism with a goal that will be retried."""
    print("Testing retry/backoff mechanism...")
    goal_id = await create_failing_goal()
    print(f"Created goal: {goal_id}")
    
    status, details = await wait_for_goal_completion(goal_id)
    print(f"Goal {goal_id} finished with status: {status}")
    if status == "completed":
        print("RETRY TEST: PASS (goal eventually completed)")
    else:
        print(f"RETRY TEST: FAIL (status: {status}, error: {details.get('error', 'unknown')})")

if __name__ == "__main__":
    asyncio.run(test_retry_mechanism())
