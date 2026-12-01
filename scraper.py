# scraper.py
import asyncio
import json
from datetime import datetime
from playwright.async_api import async_playwright

# 示範範例數據（若實際爬取時可替換為動態 DOM 抓取）
async def run_scraper():
    print(f"[{datetime.now()}] 開始執行價格爬蟲...")
    
    # 這裡放你的 Playwright 抓取邏輯
    # 模擬抓取到的最新超市數據
    scraped_data = [
        {
            "id": 1,
            "name": "維他港式奶茶 250ml x 6包",
            "category": "drinks",
            "brand": "維他",
            "image": "https://images.unsplash.com/photo-1544787219-7f47ccb76574?w=300",
            "prices": {
                "wellcome": 19.5,
                "parknshop": 18.0,
                "marketplace": 19.5,
                "aeon": 17.5
            },
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M")
        },
        {
            "id": 2,
            "name": "出前一丁麻油味即食麵 5包裝",
            "category": "food",
            "brand": "日清",
            "image": "https://images.unsplash.com/photo-1612929633738-8fe44f7ec841?w=300",
            "prices": {
                "wellcome": 22.0,
                "parknshop": 22.0,
                "marketplace": 23.5,
                "aeon": 20.9
            },
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
    ]

    # 寫入 products.json
    with open("products.json", "w", encoding="utf-8") as f:
        json.dump(scraped_data, f, ensure_ascii=False, indent=2)

    print("已成功更新 products.json！")

if __name__ == "__main__":
    asyncio.run(run_scraper())