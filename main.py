import os
import time
import requests

BJ_ID = os.getenv("SOOP_BJ_ID", "hs7542")
WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")
CHECK_SECONDS = int(os.getenv("CHECK_SECONDS", "60"))

STATION_URL = f"https://www.sooplive.com/station/{BJ_ID}"
API_URLS = [
    "https://live.sooplive.co.kr/afreeca/player_live_api.php",
    "https://live.afreecatv.com/afreeca/player_live_api.php",
]

was_live = False
last_bno = None


def get_live_info():
    for url in API_URLS:
        try:
            r = requests.post(
                url,
                data={
                    "bid": BJ_ID,
                    "type": "live",
                    "pwd": "",
                    "player_type": "html5",
                    "stream_type": "common",
                    "quality": "HD",
                },
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "Referer": STATION_URL,
                },
                timeout=10,
            )
            data = r.json()
            ch = data.get("CHANNEL", {})

            result = str(ch.get("RESULT", ""))
            if result == "1":
                title = ch.get("TITLE") or ch.get("BROAD_TITLE") or "방송 시작!"
                bno = ch.get("BNO") or ch.get("BROAD_NO") or title
                thumb = (
                    ch.get("BROAD_THUMB")
                    or ch.get("THUMBNAIL")
                    or ch.get("PREVIEW_URL")
                    or None
                )
                return {
                    "live": True,
                    "title": title,
                    "bno": str(bno),
                    "thumb": thumb,
                }
        except Exception as e:
            print("SOOP check error:", e)

    return {"live": False}


def send_discord(info):
    if not WEBHOOK_URL:
        print("DISCORD_WEBHOOK_URL is missing")
        return

    embed = {
        "title": "🔴 아이미스우님이 방송을 시작했습니다!",
        "description": f"🎮 **{info['title']}**\n\n🔗 [지금 시청하기]({STATION_URL})",
        "url": STATION_URL,
        "color": 16711680,
    }

    if info.get("thumb"):
        embed["image"] = {"url": info["thumb"]}

    payload = {
        "content": "@everyone",
        "embeds": [embed],
        "allowed_mentions": {"parse": ["everyone"]},
    }

    r = requests.post(WEBHOOK_URL, json=payload, timeout=10)
    print("Discord sent:", r.status_code, r.text)


def main():
    global was_live, last_bno

    print("SOOP Discord notifier started")
    print("BJ_ID:", BJ_ID)

    while True:
        info = get_live_info()

        if info["live"]:
            bno = info.get("bno")
            if not was_live or bno != last_bno:
                print("Live detected:", info)
                send_discord(info)
                was_live = True
                last_bno = bno
            else:
                print("Already notified")
        else:
            if was_live:
                print("Live ended")
            was_live = False
            last_bno = None

        time.sleep(CHECK_SECONDS)


if __name__ == "__main__":
    main()
