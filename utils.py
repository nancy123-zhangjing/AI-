import json
import os
import random
import string
import base64


DB_FILE = "mock_database.json"

def load_db():
    """读取本地 JSON 数据库"""
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_db(data):
    """写入本地 JSON 数据库"""
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def generate_invite_code():
    """生成 6 位随机邀请码（大写字母+数字）"""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

