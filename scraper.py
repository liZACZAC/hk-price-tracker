import asyncio
import json
import os
import urllib.parse
from datetime import datetime, timezone, timedelta
from playwright.async_api import async_playwright

# 設定要自動抓取的日常關鍵字與對應網頁分類 (food / drinks / fresh / daily)
SEARCH_TARGETS = [
    {"keyword": "鮮奶", "category": "drinks", "fallback_img": "https://images.unsplash.com/photo-1563636619-e9143da7973b?w=400&q=80"},
    {"keyword": "維他", "category": "drinks", "fallback_img": "https://images.unsplash.com/photo-1544787219-7f47ccb76574?w=400&q=80"},
    {"keyword": "可口可樂", "category": "drinks", "fallback_img": "https://images.unsplash.com/photo-1622483767028-3f66f32aef97?w=400&q=80"},
    {"keyword": "即食麵", "category": "food", "fallback_img": "https://images.unsplash.com/photo-1612929633738-8fe44f7ec841?w=400&q=80"},
    {"keyword": "香米", "category": "food", "fallback_img": "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400&q=80"},
    {"keyword": "花生油", "category": "food", "fallback_img": "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?w=400&q=80"},
    {"keyword": "蘋果", "category": "fresh", "fallback_img": "https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?w=400&q=80"},
    {"keyword": "衛生紙", "category": "daily", "fallback_img": "https://images.unsplash.com/photo-1584556812952-905ffd0c611a?w=400&q=80"},
    {"keyword": "洗衣液", "category": "daily", "fallback_img": "https://images.unsplash.com/photo-1585435557343-3b092031a831?w=400&q=80"},
    {"keyword": "洗髮露", "category": "daily", "fallback_img": "https://images.unsplash.com/photo-1556228578-0d85b1a4d571?w=400&q=80"}
]

def parse_price(store_obj):
    """安全轉換超市價格為浮點數"""
    if not store_obj or not isinstance(store_obj, dict):
        return None
    price_str = store_obj.get("Price")
    if not price_str:
        return None
    try:
        val = float(str(price_str).replace(",", "").strip())
        return val if val > 0 else None
    except ValueError:
        return None

async def scrape_all_categories():
    hk_tz = timezone(timedelta(hours=8))
    now_str = datetime.now(hk_tz).strftime("%Y-%m-%d %H:%M")

    collected_products = []
    seen_codes = set()
    product_id_counter = 1

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            locale="zh-HK",
            timezone_id="Asia/Hong_Kong"
        )
        page = await context.new_page()

        # 用來暫存當前關鍵字攔截到的 API JSON
        current_api_data = None

        async def handle_response(response):
            nonlocal current_api_data
            if "getPriceList/keyword" in response.url and response.status == 200:
                try:
                    current_api_data = await response.json()
                except Exception:
                    pass

        page.on("response", handle_response)

        for target in SEARCH_TARGETS:
            kw = target["keyword"]
            cat = target["category"]
            fallback_img = target["fallback_img"]
            current_api_data = None

            encoded_kw = urllib.parse.quote(kw)
            url = f"https://online-price-watch.consumer.org.hk/opw/search/{encoded_kw}"
            print(f"正在抓取關鍵字: {kw} ...")

            try:
                await page.goto(url, wait_until="networkidle", timeout=30000)
                await page.wait_for_timeout(2000)

                if current_api_data and isinstance(current_api_data.get("data"), list):
                    raw_items = current_api_data["data"]
                    added_count = 0

                    for item in raw_items:
                        code = item.get("code")
                        # 避免不同關鍵字搜出重複商品
                        if not code or code in seen_codes:
                            continue

                        stores_data = item.get("data", {})
                        if not isinstance(stores_data, dict):
                            continue

                        prices = {
                            "wellcome": parse_price(stores_data.get("WELLCOME")),
                            "parknshop": parse_price(stores_data.get("PARKNSHOP")),
                            "marketplace": parse_price(stores_data.get("MARKETPLACE")),
                            "aeon": parse_price(stores_data.get("AEON"))
                        }

                        # 至少有一間目標超市有價格才收錄
                        if any(v is not None for v in prices.values()):
                            seen_codes.add(code)

                            # 處理圖片網址（若官網有提供 cover 則使用官網圖，否則用分類高畫質圖）
                            cover = item.get("cover", "").strip()
                            if cover:
                                img_url = cover if cover.startswith("http") else f"https://online-price-watch.consumer.org.hk/opw/img/product/{cover}"
                            else:
                                img_url = fallback_img

                            collected_products.append({
                                "id": product_id_counter,
                                "code": code,
                                "name": item.get("name", "未知商品").strip(),
                                "category": cat,
                                "brand": item.get("brand", "").strip() or "精選品牌",
                                "image": img_url,
                                "prices": prices,
                                "last_updated": now_str
                            })
                            product_id_counter += 1
                            added_count += 1

                    print(f" -> 成功收錄 {added_count} 件商品")
                else:
                    print(f" -> 關鍵字 '{kw}' 未取得有效資料")

            except Exception as e:
                print(f" -> 抓取 '{kw}' 時發生錯誤: {e}")

            await asyncio.sleep(1.5) # 禮貌性延遲，避免請求過快

        await browser.close()

    # 寫入 products.json（僅當成功抓到資料時才覆蓋，確保網站永不開天窗）
    if len(collected_products) > 0:
        with open("products.json", "w", encoding="utf-8") as f:
            json.dump(collected_products, f, ensure_ascii=False, indent=2)
        print(f"[{now_str}] 全部完成！共寫入 {len(collected_products)} 件真實超市商品至 products.json")
    else:
        print("本次未抓到任何商品，保留原有的 products.json 不做覆蓋。")

if __name__ == "__main__":
    asyncio.run(scrape_all_categories())
