#!/usr/bin/env python3
# -*- coding=utf-8 -*-
import json
import logging
import math
import os
from hashlib import md5
from pathlib import Path
from time import time

import requests as req
from curl_cffi import requests

from det.gt4 import GT4Cracker
from login import WeiBoLogin

# 配置日志
logging.basicConfig(
    level=logging.WARNING, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class WeiBoPostAssistant:
    def validate_cookies(self, nickname: str):
        self.uid, self.cookies = WeiBoLogin().get_cookies(nickname=nickname)

    def _get_xsrf_token(self) -> str:
        res = req.get(
            "https://weibo.com/ajax/statuses/config?type=uid",
            cookies=self.cookies,
            verify=False,
        )
        print(res.text)
        return res.cookies["XSRF-TOKEN"]

    def __init__(self, nickname: str):
        self.validate_cookies(nickname)
        self.h2_session = requests.Session(impersonate="chrome131")

        self.h2_session.headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9",
            "cache-control": "no-cache",
            "content-type": "application/x-www-form-urlencoded",
            "origin": "https://card.weibo.com",
            "pragma": "no-cache",
            "priority": "u=1, i",
            "referer": "https://card.weibo.com/article/v3/editor",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        }
        self.h2_session.verify = False
        self.h2_session.timeout = 10
        self.h2_session.cookies = self.cookies
        self.xsrf_token = self._get_xsrf_token()
        self.h2_session.cookies["XSRF-TOKEN"] = self.xsrf_token

    @property
    def cur_date(self):
        from datetime import datetime

        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def create_draft(self):
        """创建草稿"""
        res = self.h2_session.post(
            "https://card.weibo.com/article/v3/aj/editor/draft/create",
            params={
                "uid": self.uid,
                "_rid": "k7XltisjTqPKY_pH",
            },
            data="&_rid=k7XltisjTqPKY_pH",
        )
        res_json = res.json()
        if str(res_json.get("code")) != "100000":
            if "未登录" in res.text:
                self.validate_cookies()
            logger.error(f"Create Draft Error: {res_json}")
            return None
        return res_json.get("data").get("id")

    def save_draft(
        self,
        draft_id: str | int,
        title: str,
        summary: str,
        content: str,
        pic_id: str,
        coll_info,
    ):
        """保存草稿"""
        params = {
            "uid": self.uid,
            "id": draft_id,
            "_rid": "OesFhY7iioN06xdp",
        }

        data = {
            "title": title,
            "type": "",
            "summary": summary,
            "writer": "",
            "cover": f"https://wx2.sinaimg.cn/large/{pic_id}.jpg",
            "content": content,
            # [{"title":"测试专栏","sibling":1,"allow_free":1,"source":0,"id":4617980903513955}]
            "collection": coll_info,
            "updated": self.cur_date,
            "id": draft_id,
            "subtitle": "",
            "extra": "null",
            "status": "0",
            "publish_at": "",
            "error_msg": "",
            "error_code": "0",
            "free_content": "",
            "is_word": "0",
            "article_recommend": "{}",
            "publish_local_at": "",
            "timestamp": "",
            "is_article_free": "0",
            "only_render_h5": "0",
            "is_ai_plugins": "0",
            "is_aigc_used": "0",
            "is_v4": "0",
            "follow_to_read": "1",
            "follow_to_read_detail[result]": "1",
            "follow_to_read_detail[x]": "0",
            "follow_to_read_detail[y]": "0",
            "follow_to_read_detail[readme_link]": "http://t.cn/A6UnJsqW",
            "follow_to_read_detail[level]": "",
            "follow_to_read_detail[daily_limit]": "1",
            "follow_to_read_detail[daily_limit_notes]": "非认证用户单日仅限1篇文章使用",
            "follow_to_read_detail[show_level_tips]": "0",
            "isreward": "0",
            "isreward_tips": "",
            "isreward_tips_url": f"https://card.weibo.com/article/v3/aj/editor/draft/applyisrewardtips?uid{self.uid}",
            "pay_setting": "[]",
            "source": "0",
            "action": "2",
            "is_single_pay_new": "",
            "money": "",
            "is_vclub_single_pay": "",
            "vclub_single_pay_money": "",
            "content_type": "0",
            "save": "1",
            "ver": "4.0",
            "_rid": "OesFhY7iioN06xdp",
        }
        res = self.h2_session.post(
            "https://card.weibo.com/article/v3/aj/editor/draft/save",
            params=params,
            data=data,
        )
        res_json = res.json()
        if str(res_json.get("code")) != "100000":
            logger.error(f"Save Draft Error: {res_json}")
            return None
        return res_json.get("data").get("id") is not None

    def post_draft(self, draft_id: str | int, title: str):
        """发布草稿"""
        params = {
            "uid": self.uid,
            "id": draft_id,
            "_rid": "7TlXbXy_PEuiitjj",
        }

        data = {
            "id": draft_id,
            "rank": "0",
            "mblog_statement": "0",
            "text": f"发布了头条文章：《{title}》",
            "only_render_h5": "0",
            "is_aigc_used": "0",
            "sync_wb": "0",
            "is_original": "0",
            "mpkey": "0",
            "time": "",
            "timestamp": "",
            "support_all_tag": "1",
            "ver": "4.0",
            "_rid": "7TlXbXy_PEuiitjj",
        }

        res = self.h2_session.post(
            "https://card.weibo.com/article/v3/aj/editor/draft/publish",
            params=params,
            data=data,
        )
        res_json = res.json()
        if str(res_json.get("code")) != "100000":
            logger.error(f"Post Draft Error: {res_json}")
            return None
        print(f"发布成功, 查询链接：{res_json['data']['url']}")

    def upload_img(self, img_path: str):
        params = {
            "app": "miniblog",
            "s": "json",
            "p": "1",
            "data": "1",
            "url": "0",
            "markpos": "1",
            "logo": "",
            "nick": "0",
            "file_source": "4",
            "_rid": "qLez-OwP9LnouNWb",
        }

        with open(img_path, "rb") as f:
            data = f.read()
        res = req.post(
            "https://picupload.weibo.com/interface/pic_upload.php",
            params=params,
            data=data,
            cookies=self.cookies,
        )
        res_json = res.json()
        print(res_json)
        if str(res_json.get("code")) != "A00006":
            logger.error(f"Upload Img Error: {res_json}")
            return None
        return res_json.get("data").get("pics").get("pic_1").get("pid")

    def check_cookies(self):
        headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9",
            "cache-control": "no-cache",
            "client-version": "v2.47.103",
            "pragma": "no-cache",
            "priority": "u=1, i",
            "referer": "https://weibo.com/",
            "sec-ch-ua": '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "server-version": "v2025.08.19.1",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "x-requested-with": "XMLHttpRequest",
            "x-xsrf-token": self.xsrf_token,
        }
        res = self.h2_session.get(
            "https://weibo.com/ajax/feed/allGroups", headers=headers
        )
        if "你的账号异常行为频率较高" in res.text:
            logger.warning(f"账号需要验证，res：{res.json()}")
        else:
            logger.info("账号无异常，继续")

    def create_collection(
        self,
        coll_title: str,
        coll_summary: str,
        coll_img_path: str,
        coll_category_name: str,
    ):
        params = {"uid": self.uid}

        # 创建专栏前查看 /data/category.json 文件
        with open(os.path.join("data", "category.json"), "r", encoding="utf-8") as f:
            category = json.load(f)

        tag_cate = [
            x["object_id"] for x in category if x["display_name"] == coll_category_name
        ][0]

        pic_id = self.upload_img(coll_img_path)

        data = f"cover=https%3A%2F%2Fwx4.sinaimg.cn%2Fbmiddle%2F{pic_id}.jpg&title={coll_title}&summary={coll_summary}&summary_images&tag_category={tag_cate}&is_pay=0"

        res = self.h2_session.post(
            "https://mp.weibo.com/collection/editoraddcollection",
            params=params,
            data=data,
        )
        res_json = res.json()
        return res_json.get("data").get("id"), coll_title

    def get_cur_user_coll_list(self):
        """获取当前用户的所有专栏"""
        params = {
            "uid": self.uid,
            "allow_pay": "1",
            "type": "1",
        }

        res = self.h2_session.get(
            "https://mp.weibo.com/collection/listcollection", params=params
        )
        res_json = res.json()
        return [
            {"name": item["title"], "id": item["id"]}
            for item in res_json["data"]["list"]
        ]

    def publish_wb(self, content: str):
        data = {
            "content": content,
            "visible": "0",
            "share_id": "",
            "vote": "",
            "media": "",
        }

        headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
            "client-version": "v2.47.89",
            "content-type": "application/x-www-form-urlencoded",
            "origin": "https://weibo.com",
            "priority": "u=1, i",
            "referer": "https://weibo.com/",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "server-version": "v2025.07.16.1",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "x-requested-with": "XMLHttpRequest",
        }

        res = self.h2_session.post(
            "https://weibo.com/ajax/statuses/update", headers=headers, data=data
        )
        if "发布成功" in res.text:
            logger.info("发布成功, 发布内容: %s", res.json()["data"]["text_raw"])

    def publish(
        self, title: str, summary: str, content: str, img_path: str, coll_info: str
    ):
        """"""
        # 创建草稿
        draft_id = self.create_draft()

        # 上传图片
        pic_id = self.upload_img(img_path)

        # 保存草稿
        self.save_draft(draft_id, title, summary, content, pic_id, coll_info)

        # 发布草稿
        self.post_draft(draft_id, title)

    @staticmethod
    def get_session_id(video_name: str, video_size: int) -> tuple[str, int]:
        timestamp = int(time() * 1000)

        processed_ts = math.floor(timestamp / 1e3)
        session_id = md5(
            f"{timestamp}|{video_size}|{video_name}|video|{processed_ts}".encode()
        ).hexdigest()

        return session_id, processed_ts

    def _init_video_json(
        self, video_name: str, video_size: int, session_id: str, processed_ts: int
    ):
        params = {
            "source": "339644097",
            "size": video_size,
            "name": video_name,
            "type": "video",
            "client": "web",
            "session_id": session_id,
        }

        headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
            "cache-control": "no-cache",
            "content-type": f"multipart/mixed; boundary=2067456weiboPro{processed_ts}",
            "origin": "https://weibo.com",
            "pragma": "no-cache",
            "priority": "u=1, i",
            "referer": "https://weibo.com/",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-site",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "x-xsrf-token": self.xsrf_token,
        }

        data = (
            '--2067456weiboPro%i\r\nContent-Disposition: form-data; name="biz_file"\r\n\r\n{"mediaprops":"{\\"screenshot\\":1}"}\r\n--2067456weiboPro%i--\r\n'
            % (processed_ts, processed_ts)
        )

        res = self.h2_session.post(
            "https://fileplatform-cn1.api.weibo.com/2/fileplatform/init.json",
            params=params,
            headers=headers,
            data=data,
        )
        res_json = res.json()
        return res_json

    @staticmethod
    def pass_icon_verify(captcha_id: str):
        result = GT4Cracker(
            captcha_id=captcha_id, captcha_type="icon", timeout=10
        ).crack()
        return result

    def _init_verify(self, captcha_id: str, session_id: str):
        headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
            "cache-control": "no-cache",
            "client-version": "v2.47.100",
            "content-type": "application/json",
            "origin": "https://weibo.com",
            "pragma": "no-cache",
            "priority": "u=1, i",
            "referer": "https://weibo.com/upload/channel",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "server-version": "v2025.08.11.1",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "x-requested-with": "XMLHttpRequest",
            "x-xsrf-token": self.xsrf_token,
        }
        result = self.pass_icon_verify(captcha_id)
        for _ in range(3):
            if result is not None:
                break
            result = self.pass_icon_verify(captcha_id)

        if result is None:
            raise Exception("pass_icon_verify failed")

        json_data = {
            "captcha_id": result["captcha_id"],
            "lot_number": result["lot_number"],
            "pass_token": result["pass_token"],
            "gen_time": result["gen_time"],
            "captcha_output": result["captcha_output"],
            "session_id": session_id,
        }

        res = self.h2_session.post(
            "https://weibo.com/ajax/multimedia/initVerify",
            headers=headers,
            json=json_data,
        )
        res_json = res.json()
        return res_json

    @staticmethod
    def _split_video(video_path, chunk_size=1024 * 8192):
        chunks = []
        with open(video_path, "rb") as f:
            while True:
                data = f.read(chunk_size)
                if not data:
                    break
                chunks.append(data)
        return chunks

    def _upload_video(
        self,
        upload_id,
        media_id,
        chunk,
        chunk_size,
        chunk_md5,
        app_auth,
        chunk_idx,
        chunk_counts,
    ):
        headers = {
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
            "Connection": "keep-alive",
            "Content-Type": "application/octet-stream",
            "Origin": "https://weibo.com",
            "Referer": "https://weibo.com/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "cross-site",
            "Sec-Fetch-Storage-Access": "active",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "X-Up-Auth": app_auth,
            "X-XSRF-TOKEN": self.xsrf_token,
            "sec-ch-ua": '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
        }

        params = {
            "source": "339644097",
            "upload_id": upload_id,
            "media_id": media_id,
            "upload_protocol": "binary",
            "type": "video",
            "client": "web",
            "check": chunk_md5,
            "index": str(chunk_idx),
            "size": str(chunk_size),
            "start_loc": str(chunk_idx * 8388608),
            "count": str(chunk_counts),
        }

        res = self.h2_session.post(
            "https://up.video.weibocdn.com/2/fileplatform/upload.json",
            params=params,
            headers=headers,
            data=chunk,
        )
        print(res.json())

    def upload_video(
        self,
        media_id: str,
        upload_id: str,
        app_auth: str,
        video_chunks: list[bytes],
        chunk_counts: int,
    ):
        for c_idx, chunk in enumerate(video_chunks):
            chunk_md5 = md5(chunk).hexdigest()

            self._upload_video(
                upload_id,
                media_id,
                chunk,
                len(chunk),
                chunk_md5,
                app_auth,
                c_idx,
                chunk_counts,
            )

    def _check_video_uploaded(
        self,
        app_auth: str,
        upload_id: str,
        media_id: str,
        chunk_counts: int,
        video_size: int | str,
    ):
        headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9",
            "content-type": "application/x-www-form-urlencoded",
            "origin": "https://weibo.com",
            "priority": "u=1, i",
            "referer": "https://weibo.com/",
            "sec-ch-ua": '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-site",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "x-up-auth": app_auth,
            "x-xsrf-token": self.xsrf_token,
        }

        data = {
            "source": "339644097",
            "upload_id": upload_id,
            "media_id": media_id,
            "upload_protocol": "binary",
            "count": str(chunk_counts),
            "action": "finish",
            "size": str(video_size),
            "client": "web",
            "status": "",
        }

        res = self.h2_session.post(
            "https://fileplatform-cn1.api.weibo.com/2/fileplatform/check.json",
            headers=headers,
            data=data,
        )
        print(res.json())

    def _multimedia_batch(self, media_id: str):
        headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9",
            "priority": "u=1, i",
            "referer": "https://weibo.com/upload/channel",
            "sec-ch-ua": '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "x-xsrf-token": self.xsrf_token,
        }

        params = {
            "ids": str(media_id),
        }

        res = self.h2_session.get(
            "https://weibo.com/ajax/multimedia/batch", params=params, headers=headers
        )
        print(res.json())

    def _publish_video(
        self,
        title: str,
        content: str,
        media_id: str,
        is_visible: bool,
    ):
        headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "zh-CN,zh;q=0.9",
            "cache-control": "no-cache",
            "client-version": "v2.47.100",
            "content-type": "application/x-www-form-urlencoded",
            "origin": "https://weibo.com",
            "pragma": "no-cache",
            "priority": "u=1, i",
            "referer": "https://weibo.com/upload/channel",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "server-version": "v2025.08.11.1",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "x-requested-with": "XMLHttpRequest",
            "x-xsrf-token": self.xsrf_token,
        }
        data = {
            "content": content,
            "vote": "",
            "media": '{"titles":[{"title":"%s","default":"true"}],"covers":[{"url":"","source":""}],"free_duration":{"start":0,"end":30},"type":"video","media_id":"%s","resource":{"video_down":1},"homemade":{"channel_ids":[""],"type":0},"approval_reprint":"1"}'
            % (title, media_id),
        }
        # 0 公开 1 自己
        if is_visible:
            data["visible"] = "0"
            data["share_id"] = ""
        else:
            data["visible"] = "1"

        response = self.h2_session.post(
            "https://weibo.com/ajax/statuses/update", headers=headers, data=data
        )
        print(response.json())

    def publish_video(
        self,
        title: str,
        content: str,
        video_path: str,
        is_visible: bool = True,
    ):
        path = Path(video_path)
        video_name = path.name
        video_size = path.stat().st_size

        chunk_data = self._split_video(video_path)
        chunk_counts = len(chunk_data)

        session_id, processed_ts = self.get_session_id(video_name, video_size)

        init_json = self._init_video_json(
            video_name, video_size, session_id, processed_ts
        )
        if init_json.get("error"):
            error_msg = init_json.get("error")
            if error_msg == "请求参数不合法":
                # 账号暂时被锁定1-2个小时
                logger.warning("user has been locked :(")
            elif error_msg == "user need identity authentication":
                logger.debug("user need to pass icon captcha :)")
                self._init_verify("b6001fba9177e0936600475d4f7cab07", session_id)
                init_json_2 = self._init_video_json(
                    video_name, video_size, session_id, processed_ts
                )
                media_id, upload_id, app_auth = (
                    init_json_2.get("media_id"),
                    init_json_2.get("upload_id"),
                    init_json_2.get("auth"),
                )

                self.upload_video(
                    media_id, upload_id, app_auth, chunk_data, chunk_counts
                )
                self._check_video_uploaded(
                    app_auth, upload_id, media_id, chunk_counts, video_size
                )
                self._multimedia_batch(media_id)

                self._publish_video(title, content, media_id, is_visible)

            elif error_msg == "abnormal account":
                logger.error("user need verify :(")
        else:
            media_id, upload_id, app_auth = (
                init_json.get("media_id"),
                init_json.get("upload_id"),
                init_json.get("auth"),
            )

            self.upload_video(media_id, upload_id, app_auth, chunk_data, chunk_counts)
            self._check_video_uploaded(
                app_auth, upload_id, media_id, chunk_counts, video_size
            )
            self._multimedia_batch(media_id)

            self._publish_video(title, content, media_id, is_visible)


if __name__ == "__main__":
    assistant = WeiBoPostAssistant(nickname="那个报纸")
    assistant.check_cookies()

    # 上传图片
    # assistant.upload_img(r"C:\Users\xeliauk\Downloads\ai.jpeg")
    # 获取视频封面
    # media_info = assistant._get_video_cover("5199194412220497")
    # print(eval(media_info))
    # assistant.publish_video(
    #     title="天上飞呀飞",
    #     content="天上飞呀飞",
    #     video_path=r"C:\Users\xeliauk\Downloads\2.mp4",
    # )

    # # 创建专栏并获取专栏id，以及专栏标题
    # coll_id,coll_title = assistant.create_collection(
    #     coll_title="测试专栏",
    #     coll_summary="111",
    #     coll_img_path=r"C:/Users/xeliauk/Pictures/WhiteSur.jpg",
    #     coll_category_name="家装家居",
    # )
    # print(coll_id,coll_title)

#     # 获取当前用户的所有专栏
#     coll_list = assistant.get_cur_user_coll_list()
#     # [{'name': '大模型', 'id': 4617981444826915}, {'name': '人工智能', 'id': 4617981272356995}]
#     print(coll_list)

#     # 发布
#     assistant.publish(
#         title="大模型时代来了：AI，不再只是“工具”，而是一场新的认知革命？",
#         summary="大模型时代来了",
#         content="""朋友，你有没有发现——

# 昨天还只能靠人工一手一脚写的新闻稿，今天已经被AI几分钟自动生成；
# 从前觉得像是“黑科技”遥不可期的智能语音助手，现在不仅能打字、能聊天，还能帮你写诗、讲故事；
# 玩游戏的时候，NPC都能开始“自作主张”跟你聊人生哲学；
# 你刷视频、看小说时下手的“短视频剧本脚本”“故事生成器”，背后几乎有个“大模型大脑”。

# 这是个震撼却非常真实的现实——大模型，正在改写我们的思维方式，甚至我们的“认知边界”。""",
#         # 0088nMRUgy1i3g9ok09sdj30cs0csaa8
#         img_path=r"C:/Users/xeliauk/Pictures/WhiteSur.jpg",
#         coll_info='[{"title":"%s","sibling":1,"allow_free":1,"source":0,"id":%s}]'
#         % (coll_list[0]["name"], coll_list[0]["id"]),
#     )
# # 发布微博
# assistant.publish_wb(
#     "[小黄人微笑]从工作效率提升到日常难题解决，大模型正悄悄改变生活。分享实用技巧，让智能工具为你减负。"
# )
