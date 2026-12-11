import asyncio
import sys
from time import monotonic
from urllib.parse import urlsplit

from playwright.async_api import Error, async_playwright


URL = "https://iphone-pay-system-eqjf6ffdu5ttbsbaamcqrt.streamlit.app/"


async def wait_for_login(page, timeout=120):
    deadline = monotonic() + timeout
    host = urlsplit(page.url).hostname
    wake_clicked = False
    while monotonic() < deadline:
        for frame in page.frames:
            if urlsplit(frame.url).hostname != host:
                continue
            try:
                if (
                    await frame.get_by_role("button", name="입장", exact=True).is_visible()
                    and await frame.get_by_text("직원 선택", exact=True).is_visible()
                    and await frame.locator('input[type="password"]').is_visible()
                ):
                    return

                wake = frame.get_by_role("button", name="Yes, get this app back up!")
                if not wake_clicked and await wake.is_visible():
                    await wake.click(timeout=5000)
                    wake_clicked = True
                    print("Wake-up requested. Waiting for the employee login form.", flush=True)
            except Error:
                # Streamlit can replace its frame when the app boots.
                if page.is_closed():
                    raise
        await asyncio.sleep(0.5)
    raise TimeoutError(f"Employee login form did not appear within {timeout}s (wake clicked: {wake_clicked}).")


async def keep_alive():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        for attempt in (1, 2):
            page = await browser.new_page()
            try:
                print(f"Checking Streamlit login (attempt {attempt}/2).", flush=True)
                await page.goto(URL, wait_until="domcontentloaded", timeout=30000)
                if urlsplit(page.url).hostname != urlsplit(URL).hostname:
                    raise RuntimeError("Streamlit redirected away from the app to another host.")
                await wait_for_login(page)
                print("Employee login form verified.", flush=True)
                return True
            except (Error, TimeoutError, RuntimeError) as exc:
                print(f"Login check failed: {str(exc).splitlines()[0]}", file=sys.stderr, flush=True)
            finally:
                await page.context.close()
        return False


if __name__ == "__main__":
    sys.exit(0 if asyncio.run(keep_alive()) else 1)
