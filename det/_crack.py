#!/usr/bin/env python3
# -*- coding=utf-8 -*-
import logging
import os
from abc import ABC, abstractmethod
from pathlib import Path
from random import randint

import cv2
import numpy as np
from curl_cffi.requests import get
from ddddocr import DdddOcr
from dotenv import load_dotenv

load_dotenv()

proxies = {
    "http": os.getenv("HTTP_PROXY"),
    "https": os.getenv("HTTPS_PROXY"),
}


class DetServe:
    def __init__(self, show_ad: bool = False) -> None:
        onnx_dir = Path(__file__).parent / "models" / "gt4.onnx"
        charsets_dir = Path(__file__).parent / "models" / "charsets.json"
        self.det = DdddOcr(show_ad=show_ad, det=True)
        self.onnx = DdddOcr(
            show_ad=show_ad,
            det=False,
            ocr=False,
            import_onnx_path=onnx_dir,
            charsets_path=charsets_dir,
        )

    def detect(self, img_content: bytes):
        return self.det.detection(img_content)

    def classification(self, img_content: bytes):
        return self.onnx.classification(img_content)


class CaptchaCracker(ABC):
    def __init__(self) -> None:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )

        self.logger = logging.getLogger("captcha_crack")
        self.logger.setLevel(logging.INFO)

        self.det_serve = DetServe()

    def crack(self): ...

    @abstractmethod
    def preprocess(self): ...

    def load_image(self, url: str) -> bytes:
        if not url.startswith("http"):
            url = f"https://static.geetest.com/{url}"
        resp = get(url, proxies=proxies, timeout=60)
        resp.raise_for_status()
        return resp.content

    @abstractmethod
    def test(self) -> None: ...

    @abstractmethod
    def execute_crack(self): ...


class SlideCaptchaCracker(CaptchaCracker):
    def crack(self, slide_img: bytes | str, bg_img: bytes | str) -> int:
        if isinstance(slide_img, str):
            slide_img = self.load_image(slide_img)

        if isinstance(bg_img, str):
            bg_img = self.load_image(bg_img)

        return self.execute_crack(slide_img, bg_img)

    def preprocess(self, img_content: bytes):
        try:
            return cv2.imdecode(
                np.frombuffer(img_content, np.uint8), cv2.IMREAD_ANYCOLOR
            )
        except Exception as e:
            self.logger.error(f"[preprocess] 图片解码失败: {e}")
            return None

    def test(self) -> None:
        result = self.crack(
            "https://static.geetest.com/captcha_v4/e70fbf1d77/slide/0af8d91d43/2022-04-21T09/slice/552119bd2af448b9a3af1ce95b887b90.png",
            "https://static.geetest.com/captcha_v4/e70fbf1d77/slide/0af8d91d43/2022-04-21T09/bg/552119bd2af448b9a3af1ce95b887b90.png",
        )
        print(f"{result=}")

    def execute_crack(self, slide_img: bytes, bg_img: bytes) -> int:
        processed_slide_img = self.preprocess(slide_img)
        processed_bg_img = self.preprocess(bg_img)

        slide_edge = cv2.Canny(processed_slide_img, 100, 200)
        bg_edge = cv2.Canny(processed_bg_img, 100, 200)

        slide_edge_rgb = cv2.cvtColor(slide_edge, cv2.COLOR_GRAY2RGB)
        bg_edge_rgb = cv2.cvtColor(bg_edge, cv2.COLOR_GRAY2RGB)

        result = cv2.matchTemplate(bg_edge_rgb, slide_edge_rgb, cv2.TM_CCOEFF_NORMED)

        _, _, _, max_loc = cv2.minMaxLoc(result)
        top_left = max_loc
        h, w = slide_edge.shape[:2]

        center_x = top_left[0] + w // 2
        center_y = top_left[1] + h // 2
        bottom_right = (top_left[0] + w, top_left[1] + h)

        cv2.rectangle(processed_bg_img, top_left, bottom_right, (0, 0, 255), 2)
        cv2.line(
            processed_bg_img,
            (center_x, 0),
            (center_x, bg_edge_rgb.shape[0]),
            (0, 255, 0),
            2,
        )
        cv2.line(
            processed_bg_img,
            (0, center_y),
            (bg_edge_rgb.shape[1], center_y),
            (0, 255, 0),
            2,
        )

        return center_x - 41


class IconCaptchaCracker(CaptchaCracker):
    ICON_MAPPING = {
        "8da090c135ff029f3b5e19f4c44f73c8.png": "u",
        "cb0eaa639b2117a69a81af3d8c1496a1.png": "d",
        "315ce8665e781dabcd1eb09d3e604803.png": "l",
        "38bd9dda695098c7dfad74c921923a7d.png": "lu",
        "502e51dbabf411beba2dcd55fd38ebbd.png": "ld",
        "2b2387f566f6a03ed594d4d7cfda471f.png": "r",
        "78dc29045d587ad054c7353732df53c5.png": "ru",
        "23ef93e6b0e0df0e15b66667c99a5fb4.png": "rd",
    }

    def crack(self, img: str | bytes, icons: list[str]) -> list:
        if isinstance(img, str):
            img = self.load_image(img)

        return self.execute_crack(img, icons)

    def preprocess(self, box: list[int], im: np.ndarray):
        x1, y1, x2, y2 = box

        img = im[y1:y2, x1:x2]
        _, img_bytes = cv2.imencode(".png", img)
        res = self.det_serve.classification(img_bytes.tobytes())
        res = res.split("_")[1]
        return res if res in self.ICON_MAPPING.values() else None

    def test(self) -> None:
        result = self.crack(
            img="captcha_v4/policy/87d2c0d959/icon/163935/2025-04-20T17/3f99716d17324c9ba3eec402121eb1d9.jpg",
            icons=[
                "nerualpic/original_icon_pic/icon_20201215/315ce8665e781dabcd1eb09d3e604803.png",
                "nerualpic/original_icon_pic/icon_20201215/38bd9dda695098c7dfad74c921923a7d.png",
                "nerualpic/original_icon_pic/icon_20201215/cb0eaa639b2117a69a81af3d8c1496a1.png",
            ],
        )
        print(f"{result=}")

    def execute_crack(self, img: bytes, icons: list[str]) -> list:
        boxes = self.det_serve.detect(img)
        im = cv2.imdecode(np.frombuffer(img, dtype=np.uint8), cv2.IMREAD_COLOR)

        box_directions = [
            {"direction": self.ICON_MAPPING.get(q.split("/")[-1], "")} for q in icons
        ]

        result = []
        useless_boxes = []

        for box in boxes:
            processed = self.preprocess(box, im)
            if not processed:
                continue

            x1, y1, x2, y2 = box
            center = [(x1 + (x2 - x1) / 2) * 33, (y1 + (y2 - y1) / 2) * 49]

            matched = False
            for box_dir in box_directions:
                if box_dir["direction"] == processed and "bbox" not in box_dir:
                    box_dir["bbox"] = center
                    matched = True
                    break

            if not matched:
                useless_boxes.append(center)

        for box_dir in box_directions:
            if "bbox" in box_dir:
                result.append(box_dir["bbox"])
            elif useless_boxes:
                result.append(useless_boxes.pop(randint(0, len(useless_boxes) - 1)))

        return result


class CaptchaCrackerFactory:
    @staticmethod
    def create_cracker(captcha_type: str) -> CaptchaCracker:
        captcha_type_map = {
            "slide": SlideCaptchaCracker,
            "icon": IconCaptchaCracker,
        }
        captcha_type = captcha_type.lower()
        if captcha_type not in captcha_type_map:
            raise ValueError(f"不支持的验证码类型：{captcha_type}")
        return captcha_type_map[captcha_type]()


if __name__ == "__main__":
    slide_cracker = CaptchaCrackerFactory.create_cracker("slide")
    icon_cracker = CaptchaCrackerFactory.create_cracker("icon")

    print("\n--- 破解滑块验证码 ---")
    slide_cracker.execute_crack()

    print("\n--- 破解图标验证码 ---")
    icon_cracker.test()
