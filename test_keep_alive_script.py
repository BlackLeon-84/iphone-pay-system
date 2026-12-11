import unittest

from playwright.async_api import async_playwright

import keep_alive_script


class KeepAliveTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        playwright = await async_playwright().start()
        self.addAsyncCleanup(playwright.stop)
        browser = await playwright.chromium.launch()
        self.page = await browser.new_page()

    async def open_page(self, html):
        await self.page.route("https://app.test/", lambda route: route.fulfill(body=html, content_type="text/html; charset=utf-8"))
        await self.page.goto("https://app.test/")

    async def check_login(self):
        await keep_alive_script.wait_for_login(self.page, timeout=2)

    async def test_wakes_app_and_waits_for_login_inside_frame(self):
        await self.page.route("https://app.test/login", lambda route: route.fulfill(
            body='<label>직원 선택</label><input type="password"><button>입장</button>',
            content_type="text/html; charset=utf-8",
        ))
        await self.open_page('''<button onclick="this.remove(); setTimeout(() => {
            document.body.appendChild(document.createElement('iframe')).src = '/login';
        }, 100)">Yes, get this app back up!</button>''')
        await self.check_login()
        self.assertTrue(await self.page.frame_locator("iframe").get_by_role("button", name="입장").is_visible())

    async def test_wake_click_without_login_is_a_failure(self):
        await self.open_page('<button onclick="this.remove()">Yes, get this app back up!</button>')
        with self.assertRaises(TimeoutError):
            await self.check_login()
