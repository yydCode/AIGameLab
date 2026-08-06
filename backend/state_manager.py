"""NPC状态管理器 - 定时批量更新NPC对话"""

import asyncio
from datetime import datetime
from typing import Any, Dict, Optional
from batch_generator import get_batch_generator

class NPCStateManager:
    """NPC状态管理器
    
    功能:
    1. 定时批量生成NPC对话(降低API成本)
    2. 缓存当前NPC状态
    3. 提供状态查询接口
    """
    
    def __init__(
        self,
        update_interval: int = 30,
        memory_store: Any = None,
        action_store: Any = None,
        player_id: str = "local_player",
    ):
        """初始化状态管理器
        
        Args:
            update_interval: 更新间隔(秒),默认30秒
        """
        self.update_interval = update_interval
        self.batch_generator = get_batch_generator()
        self.memory_store = memory_store
        self.action_store = action_store
        self.player_id = player_id
        
        # 当前状态
        self.current_dialogues: Dict[str, str] = {}
        self.last_update: Optional[datetime] = None
        self.next_update_time: Optional[datetime] = None
        
        # 后台任务
        self._update_task: Optional[asyncio.Task] = None
        self._running = False
        
        print(f"📊 NPC状态管理器初始化完成 (更新间隔: {update_interval}秒)")
    
    async def start(self):
        """启动后台更新任务"""
        if self._running:
            print("⚠️  状态管理器已在运行")
            return
        
        self._running = True
        print("🚀 启动NPC状态自动更新...")
        
        # 立即执行一次更新
        await self._update_npc_states()
        
        # 启动定时更新任务
        self._update_task = asyncio.create_task(self._auto_update_loop())
    
    async def stop(self):
        """停止后台更新任务"""
        if not self._running:
            return
        
        self._running = False
        
        if self._update_task:
            self._update_task.cancel()
            try:
                await self._update_task
            except asyncio.CancelledError:
                pass
        
        print("🛑 NPC状态自动更新已停止")
    
    async def _auto_update_loop(self):
        """自动更新循环"""
        while self._running:
            try:
                await asyncio.sleep(self.update_interval)
                await self._update_npc_states()
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"❌ 自动更新失败: {e}")
                # 继续运行,不中断
    
    async def _update_npc_states(self):
        """更新NPC状态"""
        try:
            print(f"\n🔄 [{datetime.now().strftime('%H:%M:%S')}] 开始批量更新NPC对话...")
            
            # Ambient NPC status is local preset text. Do not spend an LLM
            # request that could delay an active player conversation.
            new_dialogues = self.batch_generator._get_preset_dialogues()
            
            # 更新状态
            self.current_dialogues = new_dialogues
            self.last_update = datetime.now()
            self.next_update_time = datetime.now()
            
            # 打印更新结果
            print("📝 NPC对话已更新:")
            for npc_name, dialogue in new_dialogues.items():
                print(f"   - {npc_name}: {dialogue}")
            
        except Exception as e:
            print(f"❌ 更新NPC状态失败: {e}")
    
    def get_current_state(self) -> Dict:
        """获取当前状态"""
        # 计算下次更新倒计时
        if self.last_update:
            elapsed = (datetime.now() - self.last_update).total_seconds()
            next_update_in = max(0, int(self.update_interval - elapsed))
        else:
            next_update_in = self.update_interval
        
        return {
            "dialogues": self._apply_memory_state(self.current_dialogues),
            "last_update": self.last_update,
            "next_update_in": next_update_in
        }
    
    def get_npc_dialogue(self, npc_name: str) -> Optional[str]:
        """获取指定NPC的当前对话"""
        return self._apply_memory_state(self.current_dialogues).get(npc_name)

    def _apply_memory_state(self, dialogues: Dict[str, str]) -> Dict[str, str]:
        """Keep ambient speech consistent with authoritative NPC state cards."""
        resolved = dict(dialogues)
        if self.memory_store is None:
            return resolved

        for npc_name in resolved:
            states = {
                state["state_key"]: state
                for state in self.memory_store.get_current_state(
                    npc_name, self.player_id
                )
            }
            employment = states.get("employment.status", {}).get("value")
            task = states.get("task.current", {}).get("display_value")
            if employment == "terminated":
                if task:
                    resolved[npc_name] = f"已经离开原岗位了，现在准备{task}。"
                else:
                    resolved[npc_name] = "已经离开原岗位了，先整理心情，再想想下一步。"
            elif employment == "resigned":
                resolved[npc_name] = "已经主动离职了，正在规划接下来的生活。"
            elif task:
                resolved[npc_name] = f"正在{task}。"
            if getattr(self, "action_store", None) is not None:
                active = next(
                    (action for action in self.action_store.get_active(self.player_id)
                     if action["npc_name"] == npc_name),
                    None,
                )
                if active:
                    resolved[npc_name] = f"正在去找{active['target_npc']}。"
        return resolved
    
    async def force_update(self):
        """强制立即更新"""
        print("⚡ 强制更新NPC状态...")
        await self._update_npc_states()

# 全局单例
_state_manager = None

def get_state_manager(
    update_interval: int = 30,
    memory_store: Any = None,
    action_store: Any = None,
    player_id: str = "local_player",
) -> NPCStateManager:
    """获取状态管理器单例"""
    global _state_manager
    if _state_manager is None:
        _state_manager = NPCStateManager(update_interval, memory_store, action_store, player_id)
    elif memory_store is not None:
        _state_manager.memory_store = memory_store
        _state_manager.action_store = action_store
        _state_manager.player_id = player_id
    return _state_manager
