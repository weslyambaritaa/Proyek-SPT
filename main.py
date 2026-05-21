import asyncio
import random
import time
from multiprocessing import Pool
from threading import Lock

# =========================
# W11: SYNCHRONIZATION
# =========================
lock = Lock()
processed_files = [] # Shared resource

# =========================
# W9: FAULT TOLERANCE
# =========================
def safe_processing(file_id):
    retry = 3
    while retry > 0:
        try:
            # Simulasi kemungkinan gagal (probabilitas 30%)
            if random.random() < 0.3:
                raise Exception("Random Processing Error")

            # Simulasi proses CPU yang berat
            total = 0
            for i in range(1000000):
                total += i * i

            return f"File-{file_id} processed successfully"

        except Exception as e:
            print(f"[ERROR] File-{file_id}: {e}")
            retry -= 1
            print(f"[RETRY] Remaining retry: {retry}")

    return f"File-{file_id} FAILED"

# =========================
# W13: MULTIPROCESSING
# =========================
def multiprocessing_task(file_id):
    result = safe_processing(file_id)
    return result

# =========================
# W10: ASYNCHRONOUS PROGRAMMING
# =========================
async def async_request(file_id):
    print(f"[ASYNC] Receiving File-{file_id}")
    # Simulasi network delay tanpa memblokir server
    await asyncio.sleep(random.uniform(0.5, 2))
    return file_id

# =========================
# W12: CONCURRENCY + SYNC
# =========================
async def handle_file(file_id):
    # Mengambil data file secara asinkron
    file_data = await async_request(file_id)

    # Menjalankan tugas komputasi menggunakan CPU multiprocessing
    with Pool(processes=1) as pool:
        result = pool.apply(multiprocessing_task, (file_data,))

    # Sinkronisasi penulisan hasil akhir untuk mencegah race condition
    with lock:
        processed_files.append(result)

    print(f"[DONE] {result}")

# =========================
# MAIN EVENT LOOP
# =========================
async def main():
    start = time.time()
    tasks = []

    # Simulasi kedatangan 10 request secara bersamaan
    for i in range(10):
        tasks.append(handle_file(i))

    # Eksekusi secara konkuren
    await asyncio.gather(*tasks)

    end = time.time()

    print("\n=== FINAL RESULT ===")
    for item in processed_files:
        print(item)

    print(f"\nExecution Time: {end - start:.2f} seconds")

if __name__ == "__main__":
    asyncio.run(main())