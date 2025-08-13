#!/usr/bin/env python3
# -*- coding=utf-8 -*-

import json
import logging
import os
import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import Label

import json_repair
from curl_cffi import requests
from fake_useragent import UserAgent
from PIL import Image, ImageTk

# 配置日志
logging.basicConfig(
    level=logging.WARNING, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


class WeiBoLogin:
    def __init__(self, db_path="data/weibo_users.db"):
        self.db_path = db_path
        self.init_database()
        self.h2_session = requests.Session()
        self.h2_session.headers = {
            "referer": "https://weibo.com/",
            "Sec-Ch-Ua": '"Chromium";v="118", "Microsoft Edge";v="118", "Not=A?Brand";v="99"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": "Windows",
            "Sec-Fetch-Dest": "script",
            "Sec-Fetch-Mode": "no-cors",
            "Sec-Fetch-Site": "cross-site",
            "User_Agent": UserAgent().random,
        }
        self.h2_session.verify = False
        self.h2_session.timeout = 10

    def init_database(self):
        """初始化数据库，创建用户表"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS weibo_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uid TEXT UNIQUE NOT NULL,
                nickname TEXT NOT NULL,
                cookies TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
        conn.close()

    def save_user_info(self, uid, nickname, cookies):
        """保存用户信息到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cookies_json = json.dumps(cookies)
        current_time = datetime.now().isoformat()

        cursor.execute(
            """
            REPLACE INTO weibo_users (uid, nickname, cookies, updated_at)
            VALUES (?, ?, ?, ?)
        """,
            (uid, nickname, cookies_json, current_time),
        )

        conn.commit()
        conn.close()
        logger.info(f"用户信息已保存: {nickname} (UID: {uid})")

    def get_user_cookies(self, nickname):
        """根据nickname获取用户cookies"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT uid, cookies FROM weibo_users WHERE nickname = ?
        """,
            (nickname,),
        )

        result = cursor.fetchone()
        conn.close()

        if result:
            uid, cookies_json = result
            cookies = json.loads(cookies_json)
            logger.info(f"从数据库获取用户信息: {nickname} (UID: {uid})")
            return uid, cookies
        else:
            logger.warning(f"未找到用户: {nickname}")
            return None, None

    def list_users(self):
        """列出所有用户"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT uid, nickname, created_at, updated_at FROM weibo_users
            ORDER BY updated_at DESC
        """)

        users = cursor.fetchall()
        conn.close()

        return users

    @property
    def ts(self):
        from time import time

        return str(int(time() * 1000))

    def get_qr_code(self):
        url = f"https://login.sina.com.cn/sso/qrcode/image?entry=miniblog&size=180&callback=STK_{self.ts}"
        res = self.h2_session.get(url)
        res_json = json_repair.loads(res.text)
        image = res_json["data"]["image"].replace("\\", "")
        qrid = res_json["data"]["qrid"]
        return image, qrid

    def check_login_status(self, qrid: str):
        from time import sleep

        url = f"https://login.sina.com.cn/sso/qrcode/check?entry=sso&qrid={qrid}&callback=STK_{self.ts}"

        try_times = 0
        login_status = ""

        while try_times < 300:
            # 扫描二维码登录，每隔1秒请求一次扫码状态
            res = self.h2_session.get(url)
            res_json = json_repair.loads(res.text)
            # 50114001：二维码未扫描状态
            # 50114002：二维码已扫描未确认状态
            # 20000000：二维码已确认状态
            # 50114004：二维码已失效
            status_map = {
                "50114001": "二维码未扫描状态",
                "50114002": "二维码已扫描未确认状态",
                "20000000": "登录成功",
                "50114004": "二维码已失效",
            }
            login_status = status_map.get(str(res_json["retcode"]), "未知状态")
            logger.debug(f"当前登录状态：{login_status}")
            if login_status == "登录成功":
                return res_json["data"]["alt"]

            sleep(1)

            try_times += 1

    def init_cookie(self, alt: str):
        url = f"https://login.sina.com.cn/sso/login.php?entry=miniblog&returntype=TEXT&crossdomain=1&cdult=3&domain=weibo.com&alt={alt}&savestate=30&callback=STK_{self.ts}"
        res = self.h2_session.get(url)
        res_json = json_repair.loads(res.text)
        cross_domain_url_list = [
            x.replace("\\", "") for x in res_json["crossDomainUrlList"]
        ]
        uid = res_json["uid"]
        nickname = res_json["nick"]
        for url in cross_domain_url_list:
            self.h2_session.get(url)

        cookies = {x.name: x.value for x in self.h2_session.cookies.jar}
        self.save_user_info(uid, nickname, cookies)
        return uid, cookies

    def show_success_message(self):
        """显示登录成功提示窗口，5秒后自动关闭"""
        success_window = tk.Tk()
        success_window.title("登录成功")
        success_window.geometry("300x150")
        success_window.resizable(False, False)

        # 居中显示窗口
        success_window.eval("tk::PlaceWindow . center")

        # 成功图标和文字
        success_label = Label(
            success_window, text="✓ 登录成功！", font=("Arial", 16, "bold"), fg="green"
        )
        success_label.pack(pady=20)

        # 倒计时标签
        countdown_label = Label(
            success_window, text="窗口将在 5 秒后自动关闭", font=("Arial", 10)
        )
        countdown_label.pack(pady=10)

        # 关闭按钮
        close_button = tk.Button(
            success_window,
            text="立即关闭",
            command=success_window.destroy,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10),
        )
        close_button.pack(pady=10)

        # 倒计时功能
        countdown = [5]

        def update_countdown():
            if countdown[0] > 0:
                countdown_label.config(text=f"窗口将在 {countdown[0]} 秒后自动关闭")
                countdown[0] -= 1
                success_window.after(1000, update_countdown)
            else:
                success_window.destroy()

        # 开始倒计时
        update_countdown()

        # 显示窗口
        success_window.mainloop()

    def get_cookies(self, nickname=None):
        import threading
        from io import BytesIO

        """获取cookies，优先从数据库获取，如果不存在则通过二维码登录"""
        if nickname:
            uid, cookies = self.get_user_cookies(nickname)
            if cookies:
                return uid, cookies
            else:
                logger.info(f"数据库中未找到用户 {nickname}，需要重新登录")

        image, qrid = self.get_qr_code()
        res = self.h2_session.get(image)

        # 创建tkinter窗口显示二维码
        root = tk.Tk()
        root.title("微博登录二维码")
        root.resizable(False, False)

        # 加载并显示图像
        with Image.open(BytesIO(res.content)) as img:
            photo = ImageTk.PhotoImage(img)
            label = Label(root, image=photo)
            label.pack(padx=10, pady=10)

        # 添加提示文字
        tip_label = Label(root, text="请使用微博APP扫描二维码登录", font=("Arial", 12))
        tip_label.pack(pady=(0, 10))

        # 用于存储alt值的变量
        alt_result = [None]

        def check_status():
            """在后台线程中检查登录状态"""
            alt = self.check_login_status(qrid)
            alt_result[0] = alt
            # 在主线程中关闭窗口
            root.after(0, root.destroy)

        # 启动后台线程检查登录状态
        status_thread = threading.Thread(target=check_status, daemon=True)
        status_thread.start()

        # 显示窗口并等待
        root.mainloop()

        # 获取alt值并初始化cookie
        alt = alt_result[0]
        if alt:
            uid, cookies = self.init_cookie(alt)
            # 显示登录成功提示窗口
            self.show_success_message()
            return uid, cookies
        else:
            raise Exception("登录失败或超时")

    def add_user_to_db(self, uid: str | int, uck: str):
        """添加已有用户到数据库"""
        url = "https://weibo.com/ajax/profile/sidedetail"

        ck = (
            {r.split("=")[0]: r.split("=")[-1] for r in uck.split(";")}
            if "SUB=" in uck
            else uck
        )

        params = {"uid": str(uid), "page": "1", "feature": "0"}
        res = self.h2_session.get(url, cookies=ck, params=params)
        res_json = res.json()

        data = res_json.get("data")

        if data is None:
            raise Exception(
                f"输入的 uid -> {uid}, cookie -> {ck} 可能有问题，请检查！！！"
            )

        nickname = data["fansgroup"]["pageid_screen_name"]
        _, cookies = self.get_user_cookies(nickname)
        if cookies is None:
            self.save_user_info(uid, nickname, ck)
            logger.info(f"用户 {nickname} 已成功添加到数据库")
        else:
            self.save_user_info(uid, nickname, ck)
            logger.info(f"数据库中已存在用户 {nickname}，cookies已更新")


if __name__ == "__main__":
    login = WeiBoLogin()
    # login.get_cookies()
    login.add_user_to_db(
        6884927358,
        "SUB=_2A25FaSo0DeRxGeBG41YY8inPzjSIHXVkPzr8rDV6PUJbkdAbLWXykWpNQfmaYY4jiD33I2jcKSzdEoKIhWK9d4zp",
    )

    # # 列出所有已保存的用户
    # users = login.list_users()
    # if users:
    #     print("已保存的用户列表:")
    #     for uid, nickname, created_at, updated_at in users:
    #         print(f"  - {nickname} (UID: {uid}) - 最后更新: {updated_at}")

    #     first_user_nickname = users[0][1]
    #     print(f"\n尝试获取用户 {first_user_nickname} 的cookies:")
    #     uid, cookies = login.get_cookies(first_user_nickname)
    #     if cookies:
    #         print(f"成功获取cookies，UID: {uid}")
    #     else:
    #         print("获取失败")
    # else:
    #     print("数据库中暂无用户，将进行二维码登录:")
    #     uid, cookies = login.get_cookies()
    #     print(f"登录成功，UID: {uid}")

    #     users = login.list_users()
    #     print("\n更新后的用户列表:")
    #     for uid, nickname, created_at, updated_at in users:
    #         print(f"  - {nickname} (UID: {uid}) - 创建时间: {created_at}")
