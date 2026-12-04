from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user_optional
from app.db import SessionLocal, get_session
from app.models import Message, Search, User
from app.osint.classify import classify, normalize
from app.osint.engine import stream_search

router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("/stream")
async def search_stream(
    q: str = Query(..., min_length=1, max_length=512),
    mode: str = Query("search"),
    user: User | None = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_session),
):
    query_type = classify(q)
    target = normalize(q, query_type)
    row = Search(
        user_id=user.id if user else None,
        query=target,
        query_type=query_type,
        mode=mode if mode in {"search", "ai"} else "search",
        status="running",
        results={},
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    search_id = row.id
    user_id = user.id if user else None

    async def generate():
        final_modules = []
        record_count = 0
        status = "done"
        async for chunk in stream_search(q, row.mode):
            if chunk.startswith("event: done"):
                # parse last data line
                for line in chunk.split("\n"):
                    if line.startswith("data: "):
                        import json

                        payload = json.loads(line[6:])
                        final_modules = payload.get("modules") or []
                        record_count = payload.get("record_count") or 0
                        status = payload.get("status") or "done"
            yield chunk

        async with SessionLocal() as db:
            search = await db.get(Search, search_id)
            if search:
                search.status = status
                search.record_count = record_count
                search.results = {"modules": final_modules}
                db.add(
                    Message(
                        user_id=user_id,
                        title=f"Search finished: {target}",
                        body=f"Type: {query_type}. Records: {record_count}.",
                    )
                )
                await db.commit()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
