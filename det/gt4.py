#!/usr/bin/env python3
# -*- coding=utf-8 -*-
import os
from random import random
from time import time
from uuid import uuid4

from curl_cffi import requests
from dotenv import load_dotenv
from fake_useragent import UserAgent
from json_repair import loads as json_loads

from det._algorithm import GT4Algorithm

load_dotenv()


class GT4Cracker:
    def __init__(self, captcha_id: str, captcha_type: str, **kwargs) -> None:
        self.pass_token = None
        self.lot_number = None
        self.captcha_id = captcha_id
        self.captcha_type = captcha_type

        self._init_cls(**kwargs)

    def _init_cls(self, **kwargs) -> None:
        self.ua = UserAgent()
        self.alg = GT4Algorithm()
        self.challenge = str(uuid4())

        self.session = requests.Session(impersonate="chrome131", **kwargs)
        self.session.headers = {
            "connection": "keep-alive",
            "sec-ch-ua-platform": '"Windows"',
            "user-agent": self.ua.chrome.replace(
                self.ua.chrome.split("/")[1].split(".")[0], "131"
            ),
            "sec-ch-ua-mobile": "?0",
            "accept": "*/*",
            "sec-fetch-site": "same-origin",
            "sec-fetch-mode": "no-cors",
            "sec-fetch-dest": "script",
            "accept-encoding": "gzip, deflate, br, zstd",
            "accept-language": "en-US,en;q=0.9",
        }
        self.session.base_url = "https://gcaptcha4.geevisit.com"
        self.session.proxies = {
            "http": os.getenv("HTTP_PROXY"),
            "https": os.getenv("HTTP_PROXY"),
        }

    @property
    def gt_callback(self) -> str:
        return f"geetest_{int(random() * 10000) + int(time() * 1000)}"

    def load_captcha(self):
        params = {
            "captcha_id": self.captcha_id,
            "challenge": self.challenge,
            "client_type": "web",
            "risk_type": self.captcha_type,
            "lang": "eng",
            "callback": self.gt_callback,
        }
        resp = self.session.get("/load", params=params)
        return json_loads(resp.text)

    def verify_captcha(self, data: dict) -> dict:
        params = {
            "callback": self.gt_callback,
            "captcha_id": self.captcha_id,
            "client_type": "web",
            "lot_number": self.lot_number,
            "risk_type": self.captcha_type,
            "payload": data["payload"],
            "process_token": data["process_token"],
            "payload_protocol": "1",
            "pt": "1",
            "w": self.alg.generate_w(data, self.captcha_id, self.captcha_type),
        }
        res = self.session.get("/verify", params=params).text
        res_json = json_loads(res)["data"]

        if res_json.get("seccode") is None:
            # for _ in range(3):
            # return self.verify_captcha(data)

            # raise Exception(f"Failed to verify captcha after 3 attempts, res: {res}")
            return None

        return res_json["seccode"]

    def crack(self) -> dict:
        result = self.load_captcha()

        captcha_data = result["data"]
        self.lot_number = captcha_data["lot_number"]
        sec_code = self.verify_captcha(captcha_data)
        return sec_code


if __name__ == "__main__":
    cracker = GT4Cracker(
        "6ba6b71b4f3958a1c69ad839ba47836b", "slide", verify=False, timeout=10
    )

    print(cracker.crack())
