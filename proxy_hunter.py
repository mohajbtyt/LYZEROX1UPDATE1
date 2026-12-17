#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
proxy_hunter.py  —  صيّاد بروكسيات مجاني + فحص حقيقي
----------------------------------------------------
يسحب قوائم بروكسي مجانية من عدة مصادر، يفحص كل واحد فعلياً (هل شغال؟ شنو بلده؟
كم سرعته؟ يوصل لسيرفرات Garena لو لا؟)، ويطلع لك ملف data/proxies.txt
بالصيغة اللي تقرأها اللوحة مباشرة.

الاستخدام:
    python3 proxy_hunter.py                # سحب + فحص + كتابة data/proxies.txt
    python3 proxy_hunter.py --garena        # + فحص الوصول لسيرفر Garena (شغّله على VPS)
    python3 proxy_hunter.py --country ME    # أولوية لدول الشرق الأوسط
    python3 proxy_hunter.py --limit 5000 --workers 120
    python3 proxy_hunter.py --test-file my.txt   # يفحص قائمة عندك بدل ما يسحب
"""

import argparse
import concurrent.futures as cf
import os
import random
import re
import sys
import time

try:
    import requests
    from requests.packages.urllib3.exceptions import InsecureRequestWarning  # type: ignore
    requests.packages.urllib3.disable_warnings(InsecureRequestWarning)
except Exception:
    print("نصب requests أول:  pip install requests")
    sys.exit(1)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
OUT_FILE = os.path.join(DATA_DIR, "proxies.txt")

SOURCES = [
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/http/data.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt",
    "https://raw.githubusercontent.com/ALIILAPRO/Proxy/main/http.txt",
    "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
    "https://raw.githubusercontent.com/zloi-user/hideip.me/main/http.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt",
    "https://raw.githubusercontent.com/mertguvencli/http-proxy-list/main/proxy-list/data.txt",
]

# دول الشرق الأوسط (منطقة ME باللعبة)
ME_COUNTRIES = {"SA", "AE", "IQ", "JO", "KW", "QA", "OM", "BH", "EG", "TR", "LB", "SY", "YE", "PS", "LY", "DZ", "MA", "TN"}
# دول مقبولة كخط ثاني (سيرفرات قريبة)
NEAR_COUNTRIES = {"DE", "GB", "NL", "FR", "IT", "ES", "RO", "PL", "BG", "IN", "PK", "SG", "US", "CA"}

UA = "Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0 Mobile Safari/537.36"
CHECK_URL = "http://ip-api.com/json/?fields=status,countryCode,country,query"
CHECK_URL_ALT = "http://ipinfo.io/json"
GARENA_HOSTS = [
    "https://loginbp.ppmainecoonghj.com/",
    "https://100067.connect.garena.com/",
]


def log(msg):
    print(msg, flush=True)


def normalize(line):
    s = str(line or "").strip()
    if not s or s.startswith("#"):
        return None
    if "://" in s:
        s2 = s.split("://", 1)[1]
        scheme = s.split("://", 1)[0].lower()
        if scheme not in ("http", "https"):
            return None
        parts = s2.split(":")
        if len(parts) == 2 and parts[1].isdigit():
            return f"http://{parts[0]}:{parts[1]}"
        return s
    parts = s.split(":")
    if len(parts) == 2 and parts[1].isdigit():
        return f"http://{parts[0]}:{parts[1]}"
    if len(parts) == 4 and parts[1].isdigit():
        return f"http://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
    return None


def harvest(session, limit):
    found, seen = [], set()
    for url in SOURCES:
        try:
            r = session.get(url, timeout=25, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code != 200:
                log(f"  [!] {url.split('/')[3]} -> {r.status_code}")
                continue
            n = 0
            for raw in r.text.splitlines():
                p = normalize(raw)
                if p and p not in seen:
                    seen.add(p)
                    found.append(p)
                    n += 1
            log(f"  [+] {url.split('/')[3]}: +{n}")
        except Exception as e:
            log(f"  [!] {url.split('/')[3]}: {type(e).__name__}")
    log(f"المجموع قبل الفحص: {len(found)}")
    if limit and len(found) > limit:
        random.shuffle(found)
        found = found[:limit]
        log(f"عيّنة عشوائية للفحص: {len(found)}")
    return found


def check_one(proxy, want_garena=False):
    t0 = time.time()
    s = requests.Session()
    s.trust_env = False
    res = {"proxy": proxy, "ok": False, "cc": "", "ip": "", "ms": 0, "garena": None}
    try:
        r = s.get(CHECK_URL, proxies={"http": proxy, "https": proxy},
                  timeout=(5, 6), headers={"User-Agent": UA}, verify=False)
        cc, ip = "", ""
        if r.status_code == 200:
            try:
                j = r.json()
                if j.get("status") == "success":
                    cc, ip = str(j.get("countryCode") or ""), str(j.get("query") or "")
            except Exception:
                pass
        if not cc:
            r2 = s.get(CHECK_URL_ALT, proxies={"http": proxy, "https": proxy},
                       timeout=(5, 6), headers={"User-Agent": UA}, verify=False)
            if r2.status_code == 200:
                try:
                    j2 = r2.json()
                    cc, ip = str(j2.get("country") or ""), str(j2.get("ip") or "")
                except Exception:
                    pass
        if not cc:
            return res
        res.update(ok=True, cc=cc.upper(), ip=ip, ms=int((time.time() - t0) * 1000))
        if want_garena:
            hits = 0
            for host in GARENA_HOSTS:
                try:
                    rg = s.get(host, proxies={"http": proxy, "https": proxy},
                               timeout=(5, 8), headers={"User-Agent": UA}, verify=False)
                    if rg.status_code < 500:
                        hits += 1
                        break
                except Exception:
                    continue
            res["garena"] = hits > 0
        return res
    except Exception:
        return res
    finally:
        try:
            s.close()
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=4000, help="أقصى عدد للفحص")
    ap.add_argument("--workers", type=int, default=100, help="تزامن الفحص")
    ap.add_argument("--min-ms", type=int, default=4000, help="أقصى زمن مقبول (مللي)")
    ap.add_argument("--garena", action="store_true", help="فحص الوصول لسيرفرات Garena")
    ap.add_argument("--country", default="ME", choices=["ME", "ANY", "NEAR"], help="ترتيب أولوية الدول")
    ap.add_argument("--test-file", default="", help="افحص قائمة عندك بدل السحب")
    ap.add_argument("--out", default=OUT_FILE)
    a = ap.parse_args()

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    if a.test_file:
        with open(a.test_file, "r", encoding="utf-8", errors="ignore") as f:
            cands = [p for p in (normalize(x) for x in f.read().splitlines()) if p]
        cands = list(dict.fromkeys(cands))
        log(f"قائمة محلية: {len(cands)}")
    else:
        log("[1/3] سحب القوائم...")
        sess = requests.Session()
        sess.trust_env = False
        cands = harvest(sess, a.limit)

    log(f"[2/3] فحص {len(cands)} بروكسي (تزامن {a.workers})...")
    alive, done = [], 0
    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(check_one, p, a.garena) for p in cands]
        for fu in cf.as_completed(futs):
            done += 1
            try:
                r = fu.result()
            except Exception:
                continue
            if r["ok"] and (a.min_ms <= 0 or r["ms"] <= a.min_ms):
                if (not a.garena) or r.get("garena"):
                    alive.append(r)
            if done % 200 == 0:
                log(f"   ...{done}/{len(cands)}  شغال: {len(alive)}")

    def rank(r):
        cc = r["cc"]
        if a.country == "ANY":
            g = 1
        elif a.country == "NEAR":
            g = 0 if cc in ME_COUNTRIES else (1 if cc in NEAR_COUNTRIES else 2)
        else:
            g = 0 if cc in ME_COUNTRIES else (1 if cc in NEAR_COUNTRIES else 2)
        return (g, r["ms"])

    alive.sort(key=rank)

    log(f"[3/3] الحي: {len(alive)}  ->  {a.out}")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("# proxy_hunter auto-list  " + time.strftime("%Y-%m-%d %H:%M") + "\n")
        f.write("# format: http://ip:port\n")
        for r in alive:
            f.write(r["proxy"] + "\n")

    by_cc = {}
    for r in alive:
        by_cc[r["cc"]] = by_cc.get(r["cc"], 0) + 1
    top = sorted(by_cc.items(), key=lambda x: -x[1])[:12]
    log("توزيع الدول: " + ", ".join(f"{k}:{v}" for k, v in top))
    log("خلص. حط محتوى الملف في اللوحة > Proxies، أو خليه بمكانه data/proxies.txt")


if __name__ == "__main__":
    main()
