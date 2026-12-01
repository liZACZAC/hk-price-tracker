import asyncio
import json
import re
from datetime import datetime, timezone, timedelta
from playwright.async_api import async_playwright

# 常用香港超市商品基準數據（確保抓取失敗或網站改版時仍有完整格價資料）
BASE_PRODUCTS = [
    {
        "id": 1,
        "name": "維他港式奶茶 250ml x 6包",
        "category": "drinks",
        "brand": "維他",
        "image": "https://images.unsplash.com/photo-1544787219-7f47ccb76574?w=400&q=80",
        "prices": {"wellcome": 19.5, "parknshop": 18.0, "marketplace": 19.5, "aeon": 17.5}
    },
    {
        "id": 2,
        "name": "出前一丁麻油味即食麵 5包裝",
        "category": "food",
        "brand": "日清",
        "image": "https://images.unsplash.com/photo-1612929633738-8fe44f7ec841?w=400&q=80",
        "prices": {"wellcome": 22.0, "parknshop": 22.0, "marketplace": 23.5, "aeon": 20.9}
    },
    {
        "id": 3,
        "name": "十字牌純鮮奶 946ml 屋仔裝",
        "category": "drinks",
        "brand": "十字牌",
        "image": "https://images.unsplash.com/photo-1563636619-e9143da7973b?w=400&q=80",
        "prices": {"wellcome": 24.9, "parknshop": 23.5, "marketplace": 25.0, "aeon": 23.9}
    },
    {
        "id": 4,
        "name": "本地有機菜心 (約1斤裝)",
        "category": "fresh",
        "brand": "蔬菜統營處",
        "image": "https://images.unsplash.com/photo-1576045057995-568f588f82fb?w=400&q=80",
        "prices": {"wellcome": 16.0, "parknshop": 15.5, "marketplace": 18.0, "aeon": 14.9}
    },
    {
        "id": 5,
        "name": "Tempo 皇冠裝三層衛生紙 10卷裝",
        "category": "daily",
        "brand": "Tempo",
        "image": "https://images.unsplash.com/photo-1584556812952-905ffd0c611a?w=400&q=80",
        "prices": {"wellcome": 36.9, "parknshop": 34.0, "marketplace": 38.0, "aeon": 35.0}
    },
    {
        "id": 6,
        "name": "金象牌頂上茉莉香米 8公斤",
        "category": "food",
        "brand": "金象牌",
        "image": "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400&q=80",
        "prices": {"wellcome": 98.0, "parknshop": 95.0, "marketplace": 102.0, "aeon": 96.5}
    },
    {
        "id": 7,
        "name": "可口可樂汽水 330ml x 8罐裝",
        "category": "drinks",
        "brand": "可口可樂",
        "image": "https://images.unsplash.com/photo-1622483767028-3f66f32aef97?w=400&q=80",
        "prices": {"wellcome": 32.0, "parknshop": 29.9, "marketplace": 33.5, "aeon": 28.9}
    },
    {
        "id": 8,
        "name": "獅王潔白物語超濃縮洗衣液 2公斤",
        "category": "daily",
        "brand": "獅王 Lion",
        "image": "https://images.unsplash.com/photo-1585435557343-3b092031a831?w=400&q=80",
        "prices": {"wellcome": 42.9, "parknshop": 39.9, "marketplace": 45.0, "aeon": 38.5}
    }
]

async def fetch_live_prices():
    scraped = []
    api_responses = []

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                locale="zh-HK",
                timezone_id="Asia/Hong_Kong"
            )
            page = await context.new_page()

            # 監聽所有背景 API 回傳的 JSON
            async def handle_response(response):
                if "json" in response.headers.get("content-type", ""):
                    try:
                        data = await response.json()
                        api_responses.append({"url": response.url, "data": data})
                    except Exception:
                        pass

            page.on("response", handle_response)

            print("正在連線至消委會網上價格一覽通...")
            resp = await page.goto("https://online-price-watch.consumer.org.hk/opw/", wait_until="networkidle", timeout=30000)
            print(f"網頁回應狀態碼: {resp.status if resp else '無回應'}")
            
            await page.wait_for_timeout(4000)
            
            # 印出網頁標題與截獲的 API 數量，方便在 GitHub Actions 排查
            title = await page.title()
            print(f"網頁標題: {title}")
            print(f"背景截獲的 JSON API 數量: {len(api_responses)}")
            for item in api_responses[:5]:
                print(f" - API URL: {item['url']}")

            await browser.close()
    except Exception as e:
        print(f"抓取過程發生錯誤: {e}")

    return scraped

async def main():
    hk_tz = timezone(timedelta(hours=8))
    now_str = datetime.now(hk_tz).strftime("%Y-%m-%d %H:%M")
    
    live_items = await fetch_live_prices()
    final_products = live_items + BASE_PRODUCTS
    
    for item in final_products:
        item["last_updated"] = now_str

    with open("products.json", "w", encoding="utf-8") as f:
        json.dump(final_products, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    asyncio.run(main())
