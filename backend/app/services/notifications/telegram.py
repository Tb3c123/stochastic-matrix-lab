import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
import httpx

DATA_DIR = Path("/app/data")
CONFIG_PATH = (DATA_DIR / "telegram_config.json") if DATA_DIR.exists() else Path("/tmp/telegram_config.json")
NOTIFIED_PATH = (DATA_DIR / "telegram_notified.json") if DATA_DIR.exists() else Path("/tmp/telegram_notified.json")


def _read_json(path: Path) -> Dict[str, Any]:
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def _write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_telegram_config() -> Dict[str, Any]:
    saved = _read_json(CONFIG_PATH)
    token = (saved.get("bot_token") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    chat_id = str(saved.get("chat_id") or os.getenv("TELEGRAM_CHAT_ID") or "").strip()
    enabled = bool(saved.get("enabled", True)) and bool(token and chat_id)
    return {"bot_token": token, "chat_id": chat_id, "enabled": enabled, "configured": bool(token and chat_id)}


def save_telegram_config(bot_token: str, chat_id: str, enabled: bool = True) -> Dict[str, Any]:
    cur = get_telegram_config()
    tok = bot_token.strip() if bot_token.strip() else cur["bot_token"]
    cid = chat_id.strip() if chat_id.strip() else cur["chat_id"]
    _write_json(CONFIG_PATH, {"bot_token": tok, "chat_id": cid, "enabled": bool(enabled)})
    return get_telegram_status()


def get_telegram_status() -> Dict[str, Any]:
    cfg = get_telegram_config()
    tok = cfg["bot_token"]
    masked = f"{tok[:6]}...{tok[-4:]}" if len(tok) > 12 else ("***" if tok else "")
    return {"configured": cfg["configured"], "enabled": cfg["enabled"], "chat_id": cfg["chat_id"], "masked_token": masked}


def _already_notified(dedupe_key: str) -> bool:
    keys: List[str] = _read_json(NOTIFIED_PATH).get("keys", [])
    return dedupe_key in keys


def _mark_notified(dedupe_key: str) -> None:
    data = _read_json(NOTIFIED_PATH)
    keys: List[str] = list(data.get("keys", []))
    if dedupe_key not in keys:
        keys.append(dedupe_key)
    _write_json(NOTIFIED_PATH, {"keys": keys[-300:]})


async def send_telegram_message(text: str, dedupe_key: Optional[str] = None) -> Dict[str, Any]:
    cfg = get_telegram_config()
    if not cfg["enabled"]:
        return {"sent": False, "reason": "telegram_not_configured"}
    if dedupe_key and _already_notified(dedupe_key):
        return {"sent": False, "reason": "duplicate_skipped"}

    url = f"https://api.telegram.org/bot{cfg['bot_token']}/sendMessage"
    payload = {"chat_id": cfg["chat_id"], "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload)
        if resp.status_code == 200 and (resp.json() or {}).get("ok"):
            if dedupe_key:
                _mark_notified(dedupe_key)
            return {"sent": True}
        return {"sent": False, "reason": f"http_{resp.status_code}"}
    except Exception as exc:
        return {"sent": False, "reason": type(exc).__name__}


async def notify_live_jackpot_hit(
    source: str, game_code: str, period: str, winning_numbers: List[int],
    best_match: int, details_lines: List[str], dedupe_key: str,
) -> Dict[str, Any]:
    if best_match < 5:
        return {"sent": False, "reason": "below_5_of_6"}
    game_label = "Power 6/55" if game_code == "power_6_55" else "Mega 6/45"
    win_str = " ".join(f"{n:02d}" for n in winning_numbers)
    tier_tag = "🏆 JACKPOT 6/6!" if best_match == 6 else "🎯 TRÚNG LỚN 5/6!"
    body = "\n".join(details_lines[:6])
    msg = (
        f"<b>{tier_tag} • {game_label}</b>\n"
        f"Nguồn: <i>{source}</i> | Kỳ <b>#{period}</b>\n"
        f"Kết quả: <code>{win_str}</code>\n"
        f"{body}"
    )
    return await send_telegram_message(msg, dedupe_key=dedupe_key)
