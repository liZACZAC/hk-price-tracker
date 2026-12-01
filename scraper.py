import asyncio
import json
import re
from datetime import datetime
import pandas as pd
from playwright.async_api import async_playwright

# 測試用商品列表（可擴充至關鍵字或商品類別 URL）
TARGET_KEYWORDS = ["鮮牛奶", "公仔麵", "可口可樂", "金鑽鳳梨", "紙巾"]

async def intercept_api_data(response, scraped_api_data):
    """網絡請求截獲器：若網頁發送 API 請求回傳 JSON，自動擷取價格資料"""
    if "api/product" in response.url or "search" in response.url:
        try:
            if response.status == 200 and "application/json" in response.headers.get("content-type", ""):
                data = await response.json()
                scraped_api_data.append(data)
        except Exception:
            pass

def clean_price(price_str):
    """清理價格字串（如 '$18.50' 或 'HK$ 18.5' 轉為浮點數 18.5）"""
    if not price_str:
        return None
    match = re.search(r"(\d+(\.\d+)?)", str(price_str))
    return float(match.group(1)) if match else None

async def scrape_consumer_council_prices(keyword):
    """
    抓取消委會「網上價格一覽通」或超市平台商品資料
    """
    async with async_playwright() as p:
        # 啟動 Headless Chromium 瀏覽器
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox"]
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        page = await context.new_page()

        scraped_api_data = []
        # 監聽網絡 response，若有背景 API 回傳自動抓取
        page.on("response", lambda resp: asyncio.create_task(intercept_api_data(resp, scraped_api_data)))

        target_url = f"https://online-price-watch.consumer.org.hk/opw/search?keyword={keyword}"
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 正在檢索關鍵字: {keyword}")

        items = []
        try:
            await page.goto(target_url, wait_until="networkidle", timeout=30000)
            
            # 等待商品清單元件載入
            await page.wait_for_selector(".product-item, .item-card, table", timeout=10000)
            
            # 模擬人為滾動頁面觸發 Lazy Loading
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
            await page.wait_for_timeout(1000)

            # 抓取 DOM 中的商品卡片
            product_cards = await page.query_selector_all(".product-card, .product-item")
            
            for card in product_cards:
                name_el = await card.query_selector(".product-name, .name, h3")
                brand_el = await card.query_selector(".brand-name, .brand")
                img_el = await card.query_selector("img")
                
                name = (await name_el.inner_text()).strip() if name_el else "未知商品"
                brand = (await brand_el.inner_text()).strip() if brand_el else "通用品牌"
                img_src = await img_el.get_attribute("src") if img_el else ""

                # 提取各超市價格區塊
                wellcome_el = await card.query_selector(".price-wellcome, [data-supermarket='wellcome']")
                pns_el = await card.query_selector(".price-pns, [data-supermarket='pns']")
                aeon_el = await card.query_selector(".price-aeon, [data-supermarket='aeon']")
                marketplace_el = await card.query_selector(".price-marketplace, [data-supermarket='marketplace']")

                wellcome_price = clean_price(await wellcome_el.inner_text() if wellcome_el else None)
                pns_price = clean_price(await pns_el.inner_text() if pns_el else None)
                aeon_price = clean_price(await aeon_el.inner_text() if aeon_el else None)
                marketplace_price = clean_price(await marketplace_el.inner_text() if marketplace_el else None)

                items.append({
                    "name": name,
                    "brand": brand,
                    "image": img_src,
                    "prices": {
                        "wellcome": wellcome_price,
                        "parknshop": pns_price,
                        "aeon": aeon_price,
                        "marketplace": marketplace_price
                    },
                    "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M")
                })
        except Exception as e:
            print(f"抓取 {keyword} 時發生異常或超時: {e}")
        finally:
            await browser.close()
            
        return items

async def main():
    all_products = []
    
    for kw in TARGET_KEYWORDS:
        products = await scrape_consumer_council_prices(kw)
        all_products.extend(products)
        await asyncio.sleep(2) # 防封鎖延遲

    # 1. 寫入 JSON (可直接覆蓋前端靜態檔資料)
    with open("products.json", "w", encoding="utf-8") as f:
        json.dump(all_products, f, ensure_ascii=False, indent=2)
    print(f"成功寫入 {len(all_products)} 筆資料至 products.json")

    # 2. 轉為 Pandas DataFrame 並存為 CSV 供分析
    if all_products:
        flat_data = []
        for p in all_products:
            flat_data.append({
                "商品名稱": p["name"],
                "品牌": p["brand"],
                "惠康價格": p["prices"]["wellcome"],
                "百佳價格": p["prices"]["parknshop"],
                "AEON價格": p["prices"]["aeon"],
                "MarketPlace價格": p["prices"]["marketplace"],
                "更新時間": p["last_updated"]
            })
        df = pd.DataFrame(flat_data)
        df.to_csv("supermarket_prices.csv", index=False, encoding="utf-8-sig")
        print("成功匯出數據表單超市 price.csv")

if __name__ == "__main__":
    asyncio.run(main())