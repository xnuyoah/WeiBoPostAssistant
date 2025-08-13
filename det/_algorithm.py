#!/usr/bin/env python3
# -*- coding=utf-8 -*-
import binascii
import hashlib
import json
import random
import re
import urllib.parse

from Crypto.Cipher import AES, PKCS1_v1_5
from Crypto.PublicKey.RSA import construct
from Crypto.Util.Padding import pad

from det._crack import CaptchaCrackerFactory


class GT4Algorithm:
    def __init__(self):
        self.mapping = {"(n[2:9])+.+(n[20:27])+.+(n[4]+n[8]+n[28]+n[25])": "n[21:24]"}
        self.lot = []
        self.lot_res = []
        self._init_lot_parser()

        # RSA加密公钥
        self.encrypt_pubkey = construct(
            (
                int(
                    "00C1E3934D1614465B33053E7F48EE4EC87B14B95EF88947713D25EECBFF7E74C7977D02DC1D9451F79DD5D1C10C29ACB6A9B4D6FB7D0A0279B6719E1772565F09AF627715919221AEF91899CAE08C0D686D748B20A3603BE2318CA6BC2B59706592A9219D0BF05C9F65023A21D2330807252AE0066D59CEEFA5F2748EA80BAB81",
                    16,
                ),
                int("10001", 16),
            )
        )

    def _init_lot_parser(self):
        for key_pattern, value_pattern in self.mapping.items():
            self.lot = self._parse(key_pattern)
            self.lot_res = self._parse(value_pattern)

    @staticmethod
    def _parse_slice(slice_str):
        return [int(x) for x in slice_str.split(":")]

    @staticmethod
    def _extract(part):
        return re.search(r"\[(.*?)\]", part).group(1)

    def _parse(self, mapping_str):
        parts = mapping_str.split("+.+")
        parsed = []

        for part in parts:
            if "+" in part:
                sub_parts = [
                    self._parse_slice(self._extract(sub)) for sub in part.split("+")
                ]
                parsed.append(sub_parts)
            else:
                parsed.append([self._parse_slice(self._extract(part))])

        return parsed

    @staticmethod
    def _build_str(parsed, num):
        result = []

        for parsed_group in parsed:
            current = []
            for slice_info in parsed_group:
                start, end = (
                    slice_info[0],
                    slice_info[1] + 1 if len(slice_info) > 1 else slice_info[0] + 1,
                )
                current.append(num[start:end])
            result.append("".join(current))

        return ".".join(result)

    def get_dict(self, lot_number):
        key_path = self._build_str(self.lot, lot_number)
        value = self._build_str(self.lot_res, lot_number)

        path_parts = key_path.split(".")
        result = {}
        current = result

        for idx, part in enumerate(path_parts):
            if idx == len(path_parts) - 1:
                current[part] = value
            else:
                current[part] = current.get(part, {})
                current = current[part]

        return result

    @staticmethod
    def rand_uid():
        return "".join(
            hex(int(65536 * (1 + random.random())))[2:].zfill(4)[-4:] for _ in range(4)
        )

    @staticmethod
    def encrypt_symmetrical_1(text, key):
        cipher = AES.new(key.encode("utf-8"), AES.MODE_CBC, b"0000000000000000")
        return cipher.encrypt(pad(text.encode("utf-8"), AES.block_size))

    def encrypt_asymmetric_1(self, message):
        cipher = PKCS1_v1_5.new(self.encrypt_pubkey)
        encrypted_bytes = cipher.encrypt(message.encode("utf-8"))
        return binascii.hexlify(encrypted_bytes).decode("utf-8")

    def encrypt_w(self, raw_input, pt):
        if not pt or pt == "0":
            return urllib.parse.quote_plus(raw_input)

        if pt == "1":
            random_uid = self.rand_uid()
            enc_key = self.encrypt_asymmetric_1(random_uid)
            enc_input = self.encrypt_symmetrical_1(raw_input, random_uid)
            return binascii.hexlify(enc_input).decode() + enc_key
        else:
            raise NotImplementedError(
                "This type of encryption is not implemented yet. Create an issue"
            )

    @staticmethod
    def generate_pow(
        lot_number_pow, captcha_id_pow, hash_func, hash_version, bits, date, empty
    ):
        bit_remainder = bits % 4
        bit_division = bits // 4
        prefix = "0" * bit_division
        pow_string = f"{hash_version}|{bits}|{hash_func}|{date}|{captcha_id_pow}|{lot_number_pow}|{empty}|"

        hash_funcs = {
            "md5": hashlib.md5,
            "sha1": hashlib.sha1,
            "sha256": hashlib.sha256,
        }

        hash_function = hash_funcs[hash_func]

        thresholds = {0: None, 1: 7, 2: 3, 3: 1}
        threshold = thresholds[bit_remainder]

        while True:
            random_hex = GT4Algorithm.rand_uid()
            combined = pow_string + random_hex
            hashed_value = hash_function(combined.encode("utf-8")).hexdigest()

            if hashed_value.startswith(prefix):
                if bit_remainder == 0 or len(prefix) <= threshold:
                    return {"pow_msg": combined, "pow_sign": hashed_value}

    def generate_w(self, data, captcha_id, risk_type):
        lot_number = data["lot_number"]
        pow_detail = data["pow_detail"]

        base = {
            "YUHD": "yaNq",
            **self.generate_pow(
                lot_number,
                captcha_id,
                pow_detail["hashfunc"],
                pow_detail["version"],
                pow_detail["bits"],
                pow_detail["datetime"],
                "",
            ),
            **self.get_dict(lot_number),
            "biht": "1426265548",
            "device_id": "",
            "em": {"cp": 0, "ek": "11", "nt": 0, "ph": 0, "sc": 0, "si": 0, "wd": 1},
            "gee_guard": {
                "roe": {
                    "auh": "3",
                    "aup": "3",
                    "cdc": "3",
                    "egp": "3",
                    "res": "3",
                    "rew": "3",
                    "sep": "3",
                    "snh": "3",
                }
            },
            "ep": "123",
            "geetest": "captcha",
            "lang": "zh",
            "lot_number": lot_number,
        }

        cracker = CaptchaCrackerFactory.create_cracker(risk_type)

        if risk_type == "slide":
            left = cracker.crack(
                f"https://static.geetest.com/{data['slice']}",
                f"https://static.geetest.com/{data['bg']}",
            ) + random.uniform(0, 0.5)

            base.update(
                {
                    "passtime": random.randint(600, 1200),
                    "setLeft": left,
                    "userresponse": left / 1.0059466666666665 + 2,
                }
            )

        elif risk_type == "icon":
            base.update(
                {
                    "passtime": random.randint(600, 1200),
                    "userresponse": cracker.crack(data["imgs"], data["ques"]),
                }
            )
        else:
            raise NotImplementedError(
                f"This type ({risk_type}) of captcha is not implemented yet."
            )

        return self.encrypt_w(json.dumps(base), data["pt"])
