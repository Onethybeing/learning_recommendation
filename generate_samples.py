import asyncio
import json
import httpx
from pathlib import Path

async def fetch_student(client, student_id, port=8006):
    try:
        res = await client.post(f"http://localhost:{port}/analyze/{student_id}")
        if res.status_code == 200:
            analyze_data = res.json()
            (Path("sample_outputs") / f"{student_id}_analyze.json").write_text(json.dumps(analyze_data, indent=2))
        else:
            print(f"Analyze failed for {student_id}: {res.status_code} {res.text}")

        res_rec = await client.post(f"http://localhost:{port}/recommend/{student_id}", timeout=60.0)
        if res_rec.status_code == 200:
            rec_data = res_rec.json()
            (Path("sample_outputs") / f"{student_id}_recommend.json").write_text(json.dumps(rec_data, indent=2))
            print(f"Success for {student_id}")
        else:
            print(f"Recommend failed for {student_id}: {res_rec.status_code} {res_rec.text}")

    except Exception as e:
        print(f"Error for {student_id}: {e}")

async def main():
    Path("sample_outputs").mkdir(exist_ok=True)
    students = [f"STU_{i:03d}" for i in range(1, 11)]
    async with httpx.AsyncClient(timeout=120.0) as client:
        await asyncio.gather(*(fetch_student(client, STU_ID) for STU_ID in students))

if __name__ == "__main__":
    asyncio.run(main())
