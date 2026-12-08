from fastapi import APIRouter
from pydantic import BaseModel
from app.schemas.common import ResponseEnvelope, ErrorDetail
from app.services.notifications import get_telegram_status, save_telegram_config, send_telegram_message

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class TelegramConfigIn(BaseModel):
    bot_token: str = ""
    chat_id: str = ""
    enabled: bool = True


@router.get("/telegram/status", response_model=ResponseEnvelope)
async def telegram_status():
    return ResponseEnvelope(success=True, data=get_telegram_status())


@router.post("/telegram/config", response_model=ResponseEnvelope)
async def telegram_config(body: TelegramConfigIn):
    status = save_telegram_config(body.bot_token, body.chat_id, body.enabled)
    return ResponseEnvelope(success=True, data=status)


@router.post("/telegram/test", response_model=ResponseEnvelope)
async def telegram_test():
    res = await send_telegram_message(
        "✅ <b>Astral River • 6/6 Stochastic Lab</b>\nKết nối Telegram Bot thành công! Hệ thống sẽ tự động báo khi vé thực chiến 18:35 trúng <b>5/6</b> hoặc <b>6/6</b> (Mega 6/45 & Power 6/55)."
    )
    if not res.get("sent"):
        return ResponseEnvelope(success=False, error=ErrorDetail(code="TELEGRAM_FAILED", message=f"Gửi thất bại: {res.get('reason')}"))
    return ResponseEnvelope(success=True, data={"sent": True})
