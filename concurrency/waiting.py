# Three slow answers: one after the other, then waiting for all of them at once.
import asyncio
import time


async def ask(station):
    await asyncio.sleep(1)  # stands for an answer that takes a second to arrive
    return f"{station}: ready"


async def main():
    start = time.perf_counter()
    for station in ("north", "south", "west"):
        print(await ask(station))
    print(f"one after the other: {time.perf_counter() - start:.1f} s")

    start = time.perf_counter()
    print(await asyncio.gather(ask("north"), ask("south"), ask("west")))
    print(f"all at once: {time.perf_counter() - start:.1f} s")


asyncio.run(main())
