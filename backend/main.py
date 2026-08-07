"""赛博小镇 FastAPI 后端主程序"""

from fastapi import BackgroundTasks, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from contextlib import asynccontextmanager
import asyncio
import json
import uvicorn

from config import settings
from models import (
    ChatRequest, ChatResponse, 
    NPCStatusResponse, NPCListResponse, NPCInfo
)
from agents import get_npc_manager
from llm_gateway import ModelConfigurationRequired
from state_manager import get_state_manager

# 生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    print("\n" + "="*60)
    print("🎮 赛博小镇后端服务启动中...")
    print("="*60)
    
    # 验证配置
    settings.validate()
    
    # 初始化NPC管理器
    npc_manager = get_npc_manager()
    
    # 初始化并启动状态管理器
    state_manager = get_state_manager(
        settings.NPC_UPDATE_INTERVAL,
        memory_store=npc_manager.conversation_memory,
        action_store=npc_manager.npc_actions,
    )
    await state_manager.start()
    
    print("\n✅ 所有服务已启动!")
    print(f"📡 API地址: http://{settings.API_HOST}:{settings.API_PORT}")
    print(f"📚 API文档: http://{settings.API_HOST}:{settings.API_PORT}/docs")
    print("="*60 + "\n")
    
    yield
    
    # 关闭时
    print("\n🛑 正在关闭服务...")
    await state_manager.stop()
    print("✅ 服务已关闭\n")

# 创建FastAPI应用
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description="创业团队模拟 - 规则裁决与大模型角色协作系统",
    lifespan=lifespan
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 获取全局实例
npc_manager = None
state_manager = None
chat_generation_lock = asyncio.Lock()


async def async_chat_events(
    npc_mgr, npc_name: str, message: str, player_id: str = "player"
):
    """Bridge the blocking model token iterator into the async server."""
    loop = asyncio.get_running_loop()
    events: asyncio.Queue = asyncio.Queue()

    def produce() -> None:
        try:
            for chunk in npc_mgr.stream_chat(npc_name, message, player_id):
                loop.call_soon_threadsafe(events.put_nowait, ("token", chunk))
            loop.call_soon_threadsafe(
                events.put_nowait, ("game_state", npc_mgr.get_game_state(player_id))
            )
            loop.call_soon_threadsafe(
                events.put_nowait, ("world_state", npc_mgr.get_world_state(player_id))
            )
            loop.call_soon_threadsafe(
                events.put_nowait, ("token_usage", npc_mgr.get_token_usage(player_id))
            )
        except Exception as exc:
            loop.call_soon_threadsafe(events.put_nowait, ("error", str(exc)))
        finally:
            loop.call_soon_threadsafe(events.put_nowait, ("done", None))

    producer = asyncio.create_task(asyncio.to_thread(produce))
    try:
        while True:
            event_type, payload = await asyncio.wait_for(events.get(), timeout=30)
            if event_type == "done":
                break
            yield event_type, payload
    finally:
        await producer

def get_managers():
    """获取管理器实例"""
    global npc_manager, state_manager
    if npc_manager is None:
        npc_manager = get_npc_manager()
    if state_manager is None:
        state_manager = get_state_manager()
    return npc_manager, state_manager


def require_player_model(npc_mgr, player_id: str) -> None:
    try:
        npc_mgr.require_model(player_id)
    except ModelConfigurationRequired as exc:
        raise HTTPException(status_code=428, detail=str(exc)) from exc

# ==================== API路由 ====================

@app.get("/")
async def root():
    """根路径 - API信息"""
    return {
        "service": settings.API_TITLE,
        "version": settings.API_VERSION,
        "status": "running",
        "features": ["AI对话", "因果事件流", "创业公司模拟", "NPC记忆系统", "规则好感度"],
        "endpoints": {
            "docs": "/docs",
            "chat": "/chat",
            "chat_stream": "/chat/stream",
            "chat_websocket": "/ws/chat",
            "npcs": "/npcs",
            "npcs_status": "/npcs/status",
            "npc_memories": "/npcs/{npc_name}/memories",
            "npc_affinity": "/npcs/{npc_name}/affinity",
            "all_affinities": "/affinities"
        }
    }

@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "timestamp": "now"}

@app.post("/chat", response_model=ChatResponse)
async def chat_with_npc(request: ChatRequest):
    """与NPC对话接口
    
    玩家与指定NPC进行实时对话,使用独立的Agent处理
    """
    npc_mgr, _ = get_managers()
    
    # 验证NPC是否存在
    npc_info = npc_mgr.get_npc_info(request.npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{request.npc_name}' 不存在"
        )
    
    require_player_model(npc_mgr, request.player_id)
    try:
        # 调用NPC Agent处理对话
        async with chat_generation_lock:
            response_text = await asyncio.to_thread(
                npc_mgr.chat, request.npc_name, request.message, request.player_id
            )
        
        return ChatResponse(
            npc_name=request.npc_name,
            npc_title=npc_info["title"],
            message=response_text,
            success=True
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"对话处理失败: {str(e)}"
        )

@app.post("/chat/stream")
async def stream_chat_with_npc(request: ChatRequest):
    """Stream an NPC reply as newline-delimited JSON events."""
    npc_mgr, _ = get_managers()
    npc_info = npc_mgr.get_npc_info(request.npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{request.npc_name}' 不存在"
        )
    require_player_model(npc_mgr, request.player_id)

    async def event_stream():
        game_state = npc_mgr.get_game_state(request.player_id)
        npc_action = npc_mgr.create_dialogue_action(
            request.npc_name, request.message, request.player_id
        )
        yield json.dumps(
            {"type": "start", "npc_name": request.npc_name},
            ensure_ascii=False
        ) + "\n"
        yield json.dumps({"type": "game_state", "state": game_state}, ensure_ascii=False) + "\n"
        if npc_action:
            yield json.dumps({"type": "npc_action", "action": npc_action}, ensure_ascii=False) + "\n"
        try:
            async with chat_generation_lock:
                async for event_type, event_payload in async_chat_events(
                    npc_mgr, request.npc_name, request.message, request.player_id
                ):
                    if event_type == "error":
                        yield json.dumps(
                            {"type": "error", "message": event_payload},
                            ensure_ascii=False
                        ) + "\n"
                        return
                    if event_type == "game_state":
                        yield json.dumps(
                            {"type": "game_state", "state": event_payload},
                            ensure_ascii=False,
                        ) + "\n"
                        continue
                    if event_type == "token_usage":
                        yield json.dumps(
                            {"type": "token_usage", "usage": event_payload},
                            ensure_ascii=False,
                        ) + "\n"
                        continue
                    if event_type == "world_state":
                        yield json.dumps(
                            {"type": "world_state", "state": event_payload},
                            ensure_ascii=False,
                        ) + "\n"
                        continue
                    yield json.dumps(
                        {
                            "type": "token",
                            "npc_name": request.npc_name,
                            "text": event_payload,
                        },
                        ensure_ascii=False
                    ) + "\n"
            yield json.dumps(
                {"type": "done", "npc_name": request.npc_name},
                ensure_ascii=False
            ) + "\n"
        except Exception as exc:
            yield json.dumps(
                {"type": "error", "message": str(exc)},
                ensure_ascii=False
            ) + "\n"

    return StreamingResponse(
        event_stream(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """Deliver model tokens without blocking the FastAPI event loop."""
    await websocket.accept()
    try:
        payload = await websocket.receive_json()
        request = ChatRequest(**payload)
        npc_mgr, _ = get_managers()
        if not npc_mgr.get_npc_info(request.npc_name):
            await websocket.send_json({"type": "error", "message": "NPC不存在"})
            return
        try:
            npc_mgr.require_model(request.player_id)
        except ModelConfigurationRequired as exc:
            await websocket.send_json({"type": "error", "message": str(exc)})
            return

        game_state = npc_mgr.get_game_state(request.player_id)
        npc_action = npc_mgr.create_dialogue_action(
            request.npc_name, request.message, request.player_id
        )
        await websocket.send_json({"type": "start", "npc_name": request.npc_name})
        await websocket.send_json({"type": "game_state", "state": game_state})
        if npc_action:
            await websocket.send_json({"type": "npc_action", "action": npc_action})
        async with chat_generation_lock:
            async for event_type, event_payload in async_chat_events(
                npc_mgr, request.npc_name, request.message, request.player_id
            ):
                if event_type == "error":
                    await websocket.send_json(
                        {"type": "error", "message": event_payload}
                    )
                    return
                if event_type == "game_state":
                    await websocket.send_json({"type": "game_state", "state": event_payload})
                    continue
                if event_type == "token_usage":
                    await websocket.send_json({"type": "token_usage", "usage": event_payload})
                    continue
                if event_type == "world_state":
                    await websocket.send_json({"type": "world_state", "state": event_payload})
                    continue
                await websocket.send_json({
                    "type": "token",
                    "npc_name": request.npc_name,
                    "text": event_payload,
                })

        await websocket.send_json({"type": "done", "npc_name": request.npc_name})

        # Let Godot acknowledge the final packet before the server closes.
        # This avoids dropping queued token frames on Windows.
        try:
            await asyncio.wait_for(websocket.receive_json(), timeout=2)
        except (asyncio.TimeoutError, WebSocketDisconnect):
            pass
    except WebSocketDisconnect:
        return
    except Exception as exc:
        try:
            await websocket.send_json({"type": "error", "message": str(exc)})
        except (RuntimeError, WebSocketDisconnect):
            pass
    finally:
        try:
            await websocket.close()
        except RuntimeError:
            pass

@app.get("/npcs", response_model=NPCListResponse)
async def list_npcs():
    """获取所有NPC列表"""
    npc_mgr, _ = get_managers()
    
    npcs_data = npc_mgr.get_all_npcs()
    npcs = [NPCInfo(**npc) for npc in npcs_data]
    
    return NPCListResponse(
        npcs=npcs,
        total=len(npcs)
    )

@app.get("/game/state")
async def get_game_state(player_id: str = "player"):
    """Return persistent quests and relationships for the current player."""
    npc_mgr, _ = get_managers()
    return npc_mgr.get_game_state(player_id)

@app.get("/world/state")
async def get_world_state(player_id: str = "player"):
    """Return the authoritative startup simulation projection."""
    npc_mgr, _ = get_managers()
    return npc_mgr.get_world_state(player_id)

@app.get("/world/events")
async def get_world_events(player_id: str = "player", limit: int = 50):
    """Return recent events together with their causal links."""
    npc_mgr, _ = get_managers()
    return {"events": npc_mgr.get_world_events(player_id, limit)}

@app.post("/world/advance")
async def advance_world_day(request: dict, background_tasks: BackgroundTasks):
    """Advance deterministic simulation; only run autonomy when a model is available."""
    player_id = str(request.get("player_id", "player"))
    npc_mgr, _ = get_managers()
    state = await asyncio.to_thread(npc_mgr.advance_world_day, player_id)
    if npc_mgr.is_model_configured(player_id):
        background_tasks.add_task(npc_mgr.run_autonomous_day, player_id, int(state["day"]))
    return state


@app.post("/world/time/advance")
async def advance_world_time(request: dict, background_tasks: BackgroundTasks):
    """Advance one day period; model autonomy remains an optional AI capability."""
    player_id = str(request.get("player_id", "player"))
    npc_mgr, _ = get_managers()
    before = await asyncio.to_thread(npc_mgr.get_world_state, player_id)
    state = await asyncio.to_thread(npc_mgr.advance_world_time, player_id)
    if int(state["day"]) > int(before["day"]) and npc_mgr.is_model_configured(player_id):
        background_tasks.add_task(npc_mgr.run_autonomous_day, player_id, int(state["day"]))
    return state


@app.post("/world/risks/{risk_id}/resolve")
async def resolve_world_risk(risk_id: str, request: dict):
    """Apply one authored response to a currently visible risk."""
    player_id = str(request.get("player_id", "player"))
    action_id = str(request.get("action_id", ""))
    npc_mgr, _ = get_managers()
    try:
        return await asyncio.to_thread(npc_mgr.resolve_world_risk, player_id, risk_id, action_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/world/period-actions/{action_id}/resolve")
async def resolve_world_period_action(action_id: str, request: dict):
    """Apply one deterministic action available in the current office period."""
    player_id = str(request.get("player_id", "player"))
    npc_mgr, _ = get_managers()
    try:
        return await asyncio.to_thread(npc_mgr.resolve_world_period_action, player_id, action_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.post("/world/goal-opportunities/{opportunity_id}/resolve")
async def resolve_world_goal_opportunity(opportunity_id: str, request: dict):
    """Resolve one public goal milestone choice without requiring a model."""
    player_id = str(request.get("player_id", "player"))
    choice_id = str(request.get("choice_id", ""))
    npc_mgr, _ = get_managers()
    try:
        return await asyncio.to_thread(
            npc_mgr.resolve_world_goal_opportunity,
            player_id,
            opportunity_id,
            choice_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/world/opportunities/{opportunity_id}/resolve")
async def resolve_world_opportunity(opportunity_id: str, request: dict):
    """Resolve a model-proposed opportunity using only local rule effects."""
    player_id = str(request.get("player_id", "player"))
    choice_id = str(request.get("choice_id", ""))
    npc_mgr, _ = get_managers()
    try:
        return await asyncio.to_thread(
            npc_mgr.resolve_world_opportunity,
            player_id,
            opportunity_id,
            choice_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/world/commitments/{commitment_id}/renegotiate")
async def renegotiate_world_commitment(commitment_id: str, request: dict):
    """Apply a bounded, rule-based revision to a team commitment."""
    player_id = str(request.get("player_id", "player"))
    change_id = str(request.get("change_id", ""))
    npc_mgr, _ = get_managers()
    try:
        return await asyncio.to_thread(
            npc_mgr.renegotiate_world_commitment, player_id, commitment_id, change_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.get("/usage")
async def get_token_usage(player_id: str = "player"):
    """Return provider-reported daily and cumulative token usage."""
    npc_mgr, _ = get_managers()
    return npc_mgr.get_token_usage(player_id)


@app.get("/saves")
async def list_save_slots():
    npc_mgr, _ = get_managers()
    return {"slots": npc_mgr.list_save_slots()}


@app.post("/saves/{slot}")
async def save_game(slot: str, request: dict):
    npc_mgr, _ = get_managers()
    try:
        return npc_mgr.save_game(slot, str(request.get("label", "")))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/saves/{slot}/load")
async def load_game(slot: str):
    npc_mgr, _ = get_managers()
    try:
        return npc_mgr.load_game(slot)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.get("/settings")
async def get_runtime_settings(player_id: str = "player"):
    npc_mgr, _ = get_managers()
    return npc_mgr.get_runtime_settings(player_id)

@app.put("/settings")
async def update_runtime_settings(request: dict):
    player_id = str(request.get("player_id", "player"))
    changes = {
        key: request[key]
        for key in (
            "thinking_enabled", "max_tokens", "token_hud_visible",
            "model_id", "base_url", "api_key",
        )
        if key in request
    }
    if not changes:
        raise HTTPException(status_code=400, detail="No settings supplied")
    npc_mgr, _ = get_managers()
    try:
        return npc_mgr.update_runtime_settings(player_id, changes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.get("/actions")
async def get_active_actions(player_id: str = "player"):
    npc_mgr, _ = get_managers()
    return {"actions": npc_mgr.get_active_actions(player_id)}

@app.post("/actions/{action_id}/complete")
async def complete_action(action_id: int, player_id: str = "player"):
    npc_mgr, _ = get_managers()
    action = npc_mgr.complete_action(action_id, player_id)
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    return action

@app.post("/actions/{action_id}/collaborate")
async def collaborate_action(action_id: int, player_id: str = "player"):
    """Run the arrival meeting through the visitor and host NPC agents."""
    npc_mgr, _ = get_managers()
    require_player_model(npc_mgr, player_id)
    try:
        async with chat_generation_lock:
            return await asyncio.to_thread(
                npc_mgr.generate_action_collaboration, action_id, player_id
            )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"协作对话生成失败: {exc}")

@app.get("/npcs/status", response_model=NPCStatusResponse)
async def get_npcs_status():
    """获取所有NPC的当前状态
    
    返回批量生成的NPC对话内容,用于显示NPC的自主行为
    """
    _, state_mgr = get_managers()
    
    state = state_mgr.get_current_state()
    
    return NPCStatusResponse(
        dialogues=state["dialogues"],
        last_update=state["last_update"],
        next_update_in=state["next_update_in"]
    )

@app.post("/npcs/status/refresh")
async def refresh_npcs_status():
    """强制刷新NPC状态
    
    立即触发一次批量对话生成
    """
    _, state_mgr = get_managers()
    
    await state_mgr.force_update()
    state = state_mgr.get_current_state()
    
    return {
        "message": "NPC状态已刷新",
        "dialogues": state["dialogues"]
    }

@app.get("/npcs/{npc_name}")
async def get_npc_info(npc_name: str):
    """获取指定NPC的详细信息"""
    npc_mgr, state_mgr = get_managers()

    npc_info = npc_mgr.get_npc_info(npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{npc_name}' 不存在"
        )

    # 添加当前对话
    current_dialogue = state_mgr.get_npc_dialogue(npc_name)
    npc_info["current_dialogue"] = current_dialogue

    return npc_info

@app.get("/npcs/{npc_name}/memories")
async def get_npc_memories(
    npc_name: str, player_id: str = "player", limit: int = 10
):
    """获取NPC的记忆列表

    Args:
        npc_name: NPC名称
        limit: 返回的记忆数量限制 (默认10条)

    Returns:
        NPC的记忆列表
    """
    npc_mgr, _ = get_managers()

    # 验证NPC是否存在
    npc_info = npc_mgr.get_npc_info(npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{npc_name}' 不存在"
        )

    try:
        memories = npc_mgr.get_npc_memories(npc_name, player_id, limit)

        return {
            "npc_name": npc_name,
            "memories": memories,
            "total": len(memories)
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取记忆失败: {str(e)}"
        )

@app.delete("/npcs/{npc_name}/memories")
async def clear_npc_memories(
    npc_name: str, player_id: str = "player", memory_type: str = None
):
    """清空NPC的记忆 (用于测试)

    Args:
        npc_name: NPC名称
        memory_type: 记忆类型 (working/episodic), 不指定则清空所有

    Returns:
        操作结果
    """
    npc_mgr, _ = get_managers()

    # 验证NPC是否存在
    npc_info = npc_mgr.get_npc_info(npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{npc_name}' 不存在"
        )

    try:
        npc_mgr.clear_npc_memory(npc_name, player_id, memory_type)

        return {
            "message": f"已清空{npc_name}的记忆",
            "npc_name": npc_name,
            "memory_type": memory_type or "all"
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"清空记忆失败: {str(e)}"
        )

@app.get("/npcs/{npc_name}/affinity")
async def get_npc_affinity(npc_name: str, player_id: str = "player"):
    """获取NPC对玩家的好感度

    Args:
        npc_name: NPC名称
        player_id: 玩家ID (默认为"player")

    Returns:
        好感度信息
    """
    npc_mgr, _ = get_managers()

    # 验证NPC是否存在
    npc_info = npc_mgr.get_npc_info(npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{npc_name}' 不存在"
        )

    try:
        affinity_info = npc_mgr.get_npc_affinity(npc_name, player_id)

        return {
            "npc_name": npc_name,
            "player_id": player_id,
            **affinity_info
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取好感度失败: {str(e)}"
        )

@app.get("/affinities")
async def get_all_affinities(player_id: str = "player"):
    """获取所有NPC对玩家的好感度

    Args:
        player_id: 玩家ID (默认为"player")

    Returns:
        所有NPC的好感度信息
    """
    npc_mgr, _ = get_managers()

    try:
        affinities = npc_mgr.get_all_affinities(player_id)

        return {
            "player_id": player_id,
            "affinities": affinities
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取好感度失败: {str(e)}"
        )

@app.put("/npcs/{npc_name}/affinity")
async def set_npc_affinity(npc_name: str, affinity: float, player_id: str = "player"):
    """设置NPC对玩家的好感度 (用于测试)

    Args:
        npc_name: NPC名称
        affinity: 好感度值 (0-100)
        player_id: 玩家ID (默认为"player")

    Returns:
        操作结果
    """
    npc_mgr, _ = get_managers()

    # 验证NPC是否存在
    npc_info = npc_mgr.get_npc_info(npc_name)
    if not npc_info:
        raise HTTPException(
            status_code=404,
            detail=f"NPC '{npc_name}' 不存在"
        )

    # 验证好感度范围
    if affinity < 0 or affinity > 100:
        raise HTTPException(
            status_code=400,
            detail="好感度必须在0-100之间"
        )

    try:
        npc_mgr.set_npc_affinity(npc_name, affinity, player_id)
        affinity_info = npc_mgr.get_npc_affinity(npc_name, player_id)

        return {
            "message": f"已设置{npc_name}对玩家的好感度",
            "npc_name": npc_name,
            "player_id": player_id,
            **affinity_info
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"设置好感度失败: {str(e)}"
        )

# ==================== 主程序入口 ====================

if __name__ == "__main__":
    print("\n🚀 启动赛博小镇后端服务...")
    print(f"📍 监听地址: {settings.API_HOST}:{settings.API_PORT}")
    print(f"📖 访问文档: http://localhost:{settings.API_PORT}/docs\n")
    
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True,  # 开发模式自动重载
        log_level="info"
    )
