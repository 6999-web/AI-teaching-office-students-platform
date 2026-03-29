import requests
import json
from pathlib import Path

json_path = Path(__file__).parent / "原型图" / "表情包" / "emojis.json"
output_dir = Path(__file__).parent / "frontend" / "public" / "emojis"

with open(json_path, 'r', encoding='utf-8') as f:
    emojis = json.load(f)

print(f"共 {len(emojis)} 个表情包，使用Twemoji下载...")

success = 0
failed = []

def unicode_to_hex(code):
    code = code.strip()
    if len(code) == 1:
        return format(ord(code), 'x')
    return code

for item in emojis:
    filename = item['url'].split('/')[-1]
    base_name = filename.replace('.png', '').replace('-new', '')
    
    hex_code = unicode_to_hex(base_name)
    twemoji_url = f"https://cdn.jsdelivr.net/gh/Tarikul-Islam-Anik/Animated-Fluent-Emojis@main/Emojis/Symbols/{filename}"
    
    filepath = output_dir / filename
    
    try:
        response = requests.get(twemoji_url, timeout=15, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        if response.status_code == 200:
            with open(filepath, 'wb') as f:
                f.write(response.content)
            success += 1
            print(f"[{success}/{len(emojis)}] OK: {filename}")
        else:
            failed.append((item['name'], twemoji_url, response.status_code))
            print(f"FAILED: {filename} - HTTP {response.status_code}")
    except Exception as e:
        failed.append((item['name'], twemoji_url, str(e)))
        print(f"ERROR: {filename} - {e}")

print(f"\n完成! 成功: {success}, 失败: {len(failed)}")