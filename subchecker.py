import asyncio
import httpx
import os
from tqdm import tqdm

async def fetch_status(client, url, semaphore, results):
    async with semaphore:
        try:
            resp = await client.get(f"https://{url}", timeout=10.0)
            results.append((url, resp.status_code))
        except httpx.ConnectError:
            results.append((url, "CONN_ERR"))
        except httpx.RequestError:
            results.append((url, "FAIL"))
        except Exception:
            results.append((url, "FAIL"))

async def main():
    # Ask user for subdomain file
    sub_file = input("📄 Enter path to subdomains file: ").strip()
    if not os.path.exists(sub_file):
        print("❌ File not found.")
        return

    # Ask for concurrency (speed)
    try:
        concurrency = int(input("⚙️  Enter number of concurrent requests (e.g., 50): ").strip())
    except ValueError:
        concurrency = 50

    # Read subdomains
    with open(sub_file, "r", encoding="utf-8") as f:
        subdomains = [line.strip() for line in f if line.strip()]

    print(f"🚀 Starting scan for {len(subdomains)} subdomains...")

    os.makedirs("Results", exist_ok=True)

    results = []
    semaphore = asyncio.Semaphore(concurrency)

    # Async HTTP client
    async with httpx.AsyncClient(verify=False, follow_redirects=True) as client:
        tasks = [fetch_status(client, sub, semaphore, results) for sub in subdomains]
        for f in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="Scanning"):
            await f

    # Save results by status code
    print("💾 Saving results...")
    buckets = {}
    for url, code in results:
        code_str = str(code)
        buckets.setdefault(code_str, []).append(url)

    for code, urls in buckets.items():
        path = os.path.join("Results", f"{code}.txt")
        with open(path, "w", encoding="utf-8") as f:
            for u in urls:
                f.write(u + "\n")

    print("✅ Done! Results saved in 'Results/' folder.")

if __name__ == "__main__":
    asyncio.run(main())
