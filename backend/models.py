"""Validated request and response contracts for the game API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "npc_name": "张三",
                "message": "今天最需要先解决什么？",
                "player_id": "player",
            }
        }
    )

    npc_name: str = Field(min_length=1, max_length=64, description="NPC 名称")
    message: str = Field(min_length=1, max_length=8_000, description="玩家消息")
    player_id: str = Field(
        default="player", min_length=1, max_length=64, description="玩家标识"
    )


class ChatResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "npc_name": "张三",
                "npc_title": "AI工程师",
                "message": "先把会影响用户数据的故障处理掉。",
                "success": True,
            }
        }
    )

    npc_name: str
    npc_title: str
    message: str
    success: bool = True
    timestamp: datetime = Field(default_factory=datetime.now)


class NPCInfo(BaseModel):
    name: str
    title: str
    location: str
    activity: str
    available: bool = True


class NPCStatusResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "dialogues": {
                    "张三": "日志终于不再假装一切正常了。",
                    "李四": "我在整理下一次评审的证据。",
                    "王五": "这个按钮至少应该看起来愿意被点击。",
                },
                "last_update": "2026-08-07T10:30:00",
                "next_update_in": 25,
            }
        }
    )

    dialogues: dict[str, str]
    last_update: datetime | None = None
    next_update_in: int = Field(ge=0)


class NPCListResponse(BaseModel):
    npcs: list[NPCInfo]
    total: int = Field(ge=0)
