import asyncio
from unittest.mock import AsyncMock, patch
from app.services.notifications import telegram as tg


def test_telegram_skips_below_5_and_dedupes(tmp_path=None):
    calls = []

    class _FakeResp:
        status_code = 200
        def json(self):
            return {"ok": True}

    class _FakeClient:
        def __init__(self, *a, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): pass
        async def post(self, url, json=None):
            calls.append((url, json))
            return _FakeResp()

    orig_cfg, orig_not = tg.CONFIG_PATH, tg.NOTIFIED_PATH
    try:
        from pathlib import Path
        import uuid
        tag = uuid.uuid4().hex[:8]
        tg.CONFIG_PATH = Path(f"/tmp/tg_cfg_{tag}.json")
        tg.NOTIFIED_PATH = Path(f"/tmp/tg_not_{tag}.json")
        tg.save_telegram_config("123456:TESTTOKEN_ABC", "999888", True)

        with patch.object(tg.httpx, "AsyncClient", _FakeClient):
            r4 = asyncio.run(tg.notify_live_jackpot_hit("Vé Thực Chiến", "mega_6_45", "01598", [1, 2, 3, 4, 5, 6], 4, ["4/6"], "k4"))
            assert r4["sent"] is False and r4["reason"] == "below_5_of_6"

            r5 = asyncio.run(tg.notify_live_jackpot_hit("Vé Thực Chiến", "mega_6_45", "01598", [1, 2, 3, 4, 5, 6], 5, ["• Dãy 1: 5/6"], "k5"))
            assert r5["sent"] is True
            assert len(calls) == 1
            assert "TRÚNG LỚN 5/6" in calls[0][1]["text"]

            r_dup = asyncio.run(tg.notify_live_jackpot_hit("Vé Thực Chiến", "mega_6_45", "01598", [1, 2, 3, 4, 5, 6], 5, ["• Dãy 1: 5/6"], "k5"))
            assert r_dup["sent"] is False and r_dup["reason"] == "duplicate_skipped"
            assert len(calls) == 1
    finally:
        tg.CONFIG_PATH.unlink(missing_ok=True)
        tg.NOTIFIED_PATH.unlink(missing_ok=True)
        tg.CONFIG_PATH, tg.NOTIFIED_PATH = orig_cfg, orig_not
