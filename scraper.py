import asyncio
import json
import urllib.parse
from datetime import datetime, timezone, timedelta
from playwright.async_api import async_playwright

# 全面擴充的香港日常採購關鍵字庫
SEARCH_TARGETS = [
    # 1. 新鮮蔬菜與生果
    {"keyword": "菜心", "default_cat": "fresh", "fallback_img": "https://images.unsplash.com/photo-1576045057995-568f588f82fb?w=400&q=80"},
    {"keyword": "生菜", "default_cat": "fresh", "fallback_img": "https://images.unsplash.com/photo-1622206151226-18ca2c9ab4a1?w=400&q=80"},
    {"keyword": "西蘭花", "default_cat": "fresh", "fallback_img": "https://images.unsplash.com/photo-1459411621453-7b03977f4bfc?w=400&q=80"},
    {"keyword": "番茄", "default_cat": "fresh", "fallback_img": "https://images.unsplash.com/photo-1592924357228-91a4daadcfea?w=400&q=80"},
    {"keyword": "薯仔", "default_cat": "fresh", "fallback_img": "https://images.unsplash.com/photo-1518977676601-b53f82aba655?w=400&q=80"},
    {"keyword": "蘋果", "default_cat": "fresh", "fallback_img": "https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?w=400&q=80"},
    {"keyword": "香蕉", "default_cat": "fresh", "fallback_img": "https://images.unsplash.com/photo-1571771894821-ce9b6c11b08e?w=400&q=80"},
    {"keyword": "橙", "default_cat": "fresh", "fallback_img": "https://images.unsplash.com/photo-1547514701-42782101795e?w=400&q=80"},

    # 2. 肉類、海鮮與蛋類
    {"keyword": "雞翼", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1527477396000-e27163b481c2?w=400&q=80"},
    {"keyword": "豬扒", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1607623814075-e51df1bdc82f?w=400&q=80"},
    {"keyword": "牛肉", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1588168333986-5078d3ae3976?w=400&q=80"},
    {"keyword": "三文魚", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?w=400&q=80"},
    {"keyword": "雞蛋", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1506976785307-8732e854ad03?w=400&q=80"},
    {"keyword": "丸", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1529042410759-befb1204b468?w=400&q=80"},

    # 3. 調味料、醬料與糧油零食
    {"keyword": "豉油", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1626082927389-6cd097cdc6ec?w=400&q=80"},
    {"keyword": "蠔油", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1626082927389-6cd097cdc6ec?w=400&q=80"},
    {"keyword": "花生油", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?w=400&q=80"},
    {"keyword": "白砂糖", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1581441363689-1f3c3c414635?w=400&q=80"},
    {"keyword": "幼鹽", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1518110925495-5fe2fda0442c?w=400&q=80"},
    {"keyword": "香米", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=400&q=80"},
    {"keyword": "即食麵", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1612929633738-8fe44f7ec841?w=400&q=80"},
    {"keyword": "意粉", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1551462147-ff29053bfc14?w=400&q=80"},
    {"keyword": "午餐肉", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1544025162-d76694265947?w=400&q=80"},
    {"keyword": "餅乾", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1558961363-fa8fdf82db35?w=400&q=80"},
    {"keyword": "薯片", "default_cat": "food", "fallback_img": "https://images.unsplash.com/photo-1566478989037-eec170784d0b?w=400&q=80"},

    # 4. 飲料與乳品
    {"keyword": "鮮奶", "default_cat": "drinks", "fallback_img": "https://images.unsplash.com/photo-1563636619-e9143da7973b?w=400&q=80"},
    {"keyword": "豆奶", "default_cat": "drinks", "fallback_img": "https://images.unsplash.com/photo-1544787219-7f47ccb76574?w=400&q=80"},
    {"keyword": "檸檬茶", "default_cat": "drinks", "fallback_img": "https://images.unsplash.com/photo-1556679343-c7306c1976bc?w=400&q=80"},
    {"keyword": "可口可樂", "default_cat": "drinks", "fallback_img": "https://images.unsplash.com/photo-1622483767028-3f66f32aef97?w=400&q=80"},
    {"keyword": "咖啡", "default_cat": "drinks", "fallback_img": "https://images.unsplash.com/photo-1559496417-e7f25cb247f3?w=400&q=80"},
    {"keyword": "礦泉水", "default_cat": "drinks", "fallback_img": "https://images.unsplash.com/photo-1548839140-29a749e1cf4d?w=400&q=80"},

    # 5. 生活用品、個人護理與清潔
    {"keyword": "衛生紙", "default_cat": "daily", "fallback_img": "https://images.unsplash.com/photo-1584556812952-905ffd0c611a?w=400&q=80"},
    {"keyword": "盒裝紙巾", "default_cat": "daily", "fallback_img": "https://images.unsplash.com/photo-1584556812952-905ffd0c611a?w=400&q=80"},
    {"keyword": "洗衣液", "default_cat": "daily", "fallback_img": "https://images.unsplash.com/photo-1585435557343-3b092031a831?w=400&q=80"},
    {"keyword": "洗潔精", "default_cat": "daily", "fallback_img": "https://images.unsplash.com/photo-1585435557343-3b092031a831?w=400&q=80"},
    {"keyword": "洗髮露", "default_cat": "daily", "fallback_img": "https://images.unsplash.com/photo-1556228578-0d85b1a4d571?w=400&q=80"},
    {"keyword": "沐浴露", "default_cat": "daily", "fallback_img": "https://images.unsplash.com/photo-1556228578-0d85b1a4d571?w=400&q=80"},
    {"keyword": "牙膏", "default_cat": "daily", "fallback_img": "https://images.unsplash.com/photo-1559591937-e682143d1130?w=400&q=80"},
    {"keyword": "垃圾袋", "default_cat": "daily", "fallback_img": "https://images.unsplash.com/photo-1584556812952-905ffd0c611a?w=400&q=80"}
]

def determine_smart_category(item, default_cat):
    """
    結合消委會官方分類代碼 (cat1/cat2) 與商品名稱特徵，精準糾正跨分類誤判
    """
    name = item.get("name", "")
    cat1 = str(item.get("cat1", "")).zfill(3)  # 消委會主分類：001麵包穀類, 002奶蛋, 003糖果餅乾小食, 004米油罐頭蔬果肉類, 005飲品, 006個人護理/家居

    # 規則 1：若商品名稱明顯為加工零食、醬料、飲品或罐頭，絕不歸入「新鮮蔬菜 (fresh)」
    snack_or_processed_keywords = [
        "薯片", "蝦條", "餅", "糖", "朱古力", "醬", "汁", "湯", "罐", 
        "麵", "粉", "包", "批", "卷", "腸", "丸", "餃", "乾", "茶", "奶", "水", "飲品", "汽水"
    ]
    if any(kw in name for kw in snack_or_processed_keywords):
        if any(dkw in name for dkw in ["茶", "奶", "水", "飲品", "汽水", "汁", "咖啡", "豆漿"]):
            return "drinks"
        return "food"

    # 規則 2：依據消委會官方 cat1 主分類代碼精準映射
    if cat1 == "003":      # 糖果 / 餅乾 / 小食 -> 必屬 food
        return "food"
    elif cat1 == "005":    # 飲品 -> 必屬 drinks
        return "drinks"
    elif cat1 in ["006", "007", "008"]:  # 個人護理 / 家居清潔 / 嬰兒用品 -> 必屬 daily
        return "daily"
    elif cat1 == "001":    # 麵包蛋糕 / 穀類早餐 -> 必屬 food
        return "food"

    # 規則 3：若原本目標是 fresh，進一步確認名稱不含加工詞才保留 fresh
    if default_cat == "fresh":
        return "fresh"

    return default_cat

def parse_price(store_obj):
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

        await page.goto("https://online-price-watch.consumer.org.hk/opw/", wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(1500)

        for idx, target in enumerate(SEARCH_TARGETS, 1):
            kw = target["keyword"]
            default_cat = target["default_cat"]
            fallback_img = target["fallback_img"]

            encoded_kw = urllib.parse.quote(kw)
            api_url = f"https://online-price-watch.consumer.org.hk/opw/getPriceList/keyword/{encoded_kw}?start=0&length=40&order=asc&sortby=index"
            print(f"[{idx}/{len(SEARCH_TARGETS)}] 正在抓取: {kw} ...")

            try:
                response = await page.request.get(api_url, timeout=20000)
                if response.status == 200:
                    api_data = await response.json()
                    raw_items = api_data.get("data", [])
                    added_count = 0

                    for item in raw_items:
                        code = item.get("code")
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

                        if any(v is not None for v in prices.values()):
                            seen_codes.add(code)

                            # 呼叫智能分類糾正器
                            final_category = determine_smart_category(item, default_cat)

                            cover = item.get("cover", "").strip()
                            if cover:
                                img_url = cover if cover.startswith("http") else f"https://online-price-watch.consumer.org.hk/opw/img/product/{cover}"
                            else:
                                img_url = fallback_img

                            collected_products.append({
                                "id": product_id_counter,
                                "code": code,
                                "name": item.get("name", "未知商品").strip(),
                                "category": final_category,
                                "brand": item.get("brand", "").strip() or "精選品牌",
                                "image": img_url,
                                "prices": prices,
                                "last_updated": now_str
                            })
                            product_id_counter += 1
                            added_count += 1

                    print(f" -> 成功收錄 {added_count} 件商品 (累計: {len(collected_products)} 件)")
            except Exception as e:
                print(f" -> 抓取 '{kw}' 時發生錯誤: {e}")

            await asyncio.sleep(0.8)

        await browser.close()

    if len(collected_products) > 0:
        with open("products.json", "w", encoding="utf-8") as f:
            json.dump(collected_products, f, ensure_ascii=False, indent=2)
        print(f"[{now_str}] 全部完成！共寫入 {len(collected_products)} 件真實超市商品至 products.json")

if __name__ == "__main__":
    asyncio.run(scrape_all_categories())
