import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("TELEGRAM_CHANNEL_ID", "@Hiyaw_WorshipET").strip()
SLOT_OVERRIDE = os.environ.get("POST_SLOT", "").strip()

EAT = timezone(timedelta(hours=3))


def telegram_request(method: str, payload: dict) -> dict:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram API error ({e.code}): {body}") from e


def determine_slot(now_eat: datetime) -> str:
    if SLOT_OVERRIDE:
        return SLOT_OVERRIDE
    hour = now_eat.hour
    if 4 <= hour < 12:
        return "morning"
    if 18 <= hour < 20:
        return "evening_1"
    if hour == 20:
        return "evening_2"
    if 21 <= hour <= 23:
        return "evening_3"
    return "morning"


def main() -> None:
    if not BOT_TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    script_dir = os.path.dirname(os.path.abspath(__file__))
    content_path = os.path.join(script_dir, "content.json")
    with open(content_path, "r", encoding="utf-8") as f:
        content = json.load(f)

    now_eat = datetime.now(EAT)
    day_index = now_eat.date().toordinal()
    slot = determine_slot(now_eat)

    print(f"EAT time: {now_eat.isoformat()} | Slot: {slot}")

    if slot == "morning":
        verses = content["morning_verses"]
        item = verses[day_index % len(verses)]
        text = (
            f"🌅 <b>የጠዋት የምስጋና ቃል</b>\n\n"
            f"«{item['verse']}»\n"
            f"📖 <i>{item['reference']}</i>\n\n"
            f"🙏 {item['prayer']}\n\n"
            f"#ምስጋና #የእለቱ_ቃል #HiyawWorship"
        )
        res = telegram_request(
            "sendMessage",
            {
                "chat_id": CHANNEL_ID,
                "text": text,
                "parse_mode": "HTML",
            },
        )
        print("Morning verse sent:", res.get("ok"))
    elif slot in ("evening_1", "evening_2", "evening_3"):
        quiz_index_in_day = {"evening_1": 0, "evening_2": 1, "evening_3": 2}[slot]
        quizzes = content["evening_quizzes"]
        idx = (day_index * 3 + quiz_index_in_day) % len(quizzes)
        quiz = quizzes[idx]
        payload = {
            "chat_id": CHANNEL_ID,
            "question": quiz["question"][:300],
            "options": [{"text": opt[:100]} for opt in quiz["options"]],
            "is_anonymous": True,
            "type": "quiz",
            "correct_option_id": quiz["correct_option_id"],
        }
        if quiz.get("explanation"):
            payload["explanation"] = quiz["explanation"][:200]
        res = telegram_request("sendPoll", payload)
        print(f"Quiz poll ({slot}) sent:", res.get("ok"))
    else:
        print(f"Unknown slot '{slot}', nothing sent.")


if __name__ == "__main__":
    main()