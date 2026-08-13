import asyncio
import uuid
import httpx
from datetime import datetime

BASE_URL = "http://localhost:8000"  # Assuming the API is running locally on port 8000

async def create_goal(title, description):
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(f"{BASE_URL}/goals", json={
            "title": title,
            "description": description
        })
        r.raise_for_status()
        return r.json()["id"]

async def wait_for_goal(goal_id, max_wait=300):
    start_time = datetime.now()
    async with httpx.AsyncClient(timeout=30) as client:
        while (datetime.now() - start_time).total_seconds() < max_wait:
            r = await client.get(f"{BASE_URL}/goals/{goal_id}")
            r.raise_for_status()
            status = r.json()["status"]
            if status in ["completed", "failed"]:
                return status
            await asyncio.sleep(5)
    return "timeout"

async def stress_test(num_goals=20):
    print(f"Starting stress test with {num_goals} goals...")
    tasks = []
    for i in range(num_goals):
        title = f"Stress Test Goal {i} - {uuid.uuid4().hex[:8]}"
        description = "Simply reply with 'Success'"
        tasks.append(create_goal(title, description))
    
    goal_ids = await asyncio.gather(*tasks)
    print(f"Created {len(goal_ids)} goals. Waiting for completion...")
    
    # Manually trigger the worker if needed (though it should be running)
    # Actually, in this test setup, I should make sure the worker is running.
    
    completion_tasks = [wait_for_goal(gid) for gid in goal_ids]
    statuses = await asyncio.gather(*completion_tasks)
    
    results = {}
    for s in statuses:
        results[s] = results.get(s, 0) + 1
    
    print(f"Test complete. Results: {results}")
    if results.get("completed", 0) == num_goals:
        print("STRESS TEST PASS")
    else:
        print("STRESS TEST FAIL")

if __name__ == "__main__":
    asyncio.run(stress_test())
