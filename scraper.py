import asyncio
import json
import urllib.parse
from datetime import datetime, timezone, timedelta
from playwright.async_api import async_playwright

async def inspect_api_json():
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                locale="zh-HK"
            )
            page = await context.new_page()

            api_data = None

            async def handle_response(response):
                nonlocal api_data
                if "getPriceList/keyword" in response.url and response.status == 200:
                    try:
                        api_data = await response.json()
                    except Exception as e:
                        print(f"解析 JSON 失敗: {e}")

            page.on("response", handle_response)

            # 直接前往搜尋結果頁觸發 API
            kw = urllib.parse.quote("牛奶")
            await page.goto(f"https://online-price-watch.consumer.org.hk/opw/search/{kw}", wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(3000)

            if api_data:
                print("成功取得 API JSON 結構！")
                # 印出最外層的 keys
                if isinstance(api_data, dict):
                    print("JSON 頂層 Keys:", list(api_data.keys()))
                    # 找出包含商品列表的欄位並印出第一筆資料
                    for k, v in api_data.items():
                        if isinstance(v, list) and len(v) > 0:
                            print(f"欄位 '{k}' 共 {len(v)} 筆資料，第 1 筆範例：")
                            print(json.dumps(v[0], ensure_ascii=False, indent=2))
                            break
                elif isinstance(api_data, list) and len(api_data) > 0:
                    print(f"JSON 為列表格式，共 {len(api_data)} 筆，第 1 筆範例：")
                    print(json.dumps(api_data[0], ensure_ascii=False, indent=2))
            else:
                print("未攔截到 getPriceList 回應")

            await browser.close()
    except Exception as e:
        print(f"發生錯誤: {e}")

if __name__ == "__main__":
    asyncio.run(inspect_api_json())
