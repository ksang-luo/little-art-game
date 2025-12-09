import os
import requests
import json
import time
import re

# 配置
SAVE_DIR = "assets/images"
JSON_FILE = "art_data.json"
TARGET_COUNT_PER_ARTIST = 20  # 每位画家下载多少张

# 艺术家关键词 (Met Museum API)
ARTISTS = {
    "Vincent van Gogh": {"name_cn": "梵高", "style": "后印象派"},
    "Claude Monet": {"name_cn": "莫奈", "style": "印象派"},
    "Katsushika Hokusai": {"name_cn": "葛饰北斋", "style": "浮世绘"},
    "Henri Rousseau": {"name_cn": "卢梭", "style": "素人艺术"},
    "Piet Mondrian": {"name_cn": "蒙德里安", "style": "风格派"}
}

# 确保目录存在
if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)

def sanitize_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "", name).replace(" ", "_")

def download_image(url, filepath):
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            with open(filepath, 'wb') as f:
                f.write(response.content)
            return True
    except Exception as e:
        print(f"下载失败: {e}")
    return False

def main():
    database = []
    
    print("🎨 开始构建本地艺术数据库...")

    for artist_en, info in ARTISTS.items():
        print(f"\n正在搜索: {info['name_cn']} ({artist_en})...")
        
        # 1. 搜索 Object IDs
        search_url = f"https://collectionapi.metmuseum.org/public/collection/v1/search?hasImages=true&q={artist_en}"
        try:
            res = requests.get(search_url).json()
            object_ids = res.get('objectIDs', [])
        except:
            print("搜索API连接失败")
            continue

        count = 0
        # 2. 遍历 ID 获取详情并下载
        for obj_id in object_ids:
            if count >= TARGET_COUNT_PER_ARTIST:
                break
            
            details_url = f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{obj_id}"
            try:
                obj_data = requests.get(details_url).json()
                
                # 检查数据质量 (必须有图，且作者名字匹配以防搜索误差)
                if not obj_data.get('primaryImageSmall') or artist_en not in obj_data.get('artistDisplayName', ''):
                    continue

                title = obj_data.get('title', '无题')
                img_url = obj_data.get('primaryImageSmall') # 使用小图节省空间
                
                # 生成文件名
                file_name = f"{sanitize_filename(info['name_cn'])}_{obj_id}.jpg"
                local_path = os.path.join(SAVE_DIR, file_name)
                
                # 下载图片
                print(f"[{count+1}/{TARGET_COUNT_PER_ARTIST}] 下载中: {title[:20]}...", end="\r")
                if download_image(img_url, local_path):
                    # 添加到数据库
                    database.append({
                        "id": obj_id,
                        "title": title,
                        "artist": info['name_cn'],
                        "style": info['style'],
                        "desc": f"这是{info['name_cn']}创作于{obj_data.get('objectDate', '未知年份')}的作品。", # 简单模拟描述
                        "url": local_path.replace("\\", "/") # 修正Windows路径
                    })
                    count += 1
                
                time.sleep(0.2) # 礼貌请求，防止封IP

            except Exception as e:
                continue

    # 3. 保存数据到 JSON
    with open(JSON_FILE, 'w', encoding='utf-8') as f:
        json.dump(database, f, ensure_ascii=False, indent=2)

    print(f"\n\n✅ 完成！共获取 {len(database)} 张图片。")
    print(f"数据已保存到 {JSON_FILE}")

if __name__ == "__main__":
    main()