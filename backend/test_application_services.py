import json
from types import SimpleNamespace

from autonomy_service import AutonomyService
from dialogue_service import DialogueService, NPCDialogueAgent
from world_command_service import WorldCommandService


class FakeLLM:
    def is_configured(self, _runtime):
        return True

    def stream_text(self, **_kwargs):
        yield "我会先确认风险。", None
        yield "", {"input_cache_hit": 0, "input_cache_miss": 12, "output_tokens": 7}

    def effective_config(self, _runtime):
        return SimpleNamespace(model_id="test-model")


class FakeMemory:
    def __init__(self):
        self.prepared = []
        self.turns = []

    def prepare_turn(self, *args):
        self.prepared.append(args)
        return [42]

    def build_context(self, *_args):
        return ""

    def add_turn(self, **kwargs):
        self.turns.append(kwargs)


class FakeRelationship:
    def __init__(self):
        self.updated = []

    def get_affinity(self, *_args):
        return 60.0

    def get_affinity_level(self, _affinity):
        return "协作"

    def get_affinity_modifier(self, _affinity):
        return "可以直接讨论分歧"

    def analyze_and_update_affinity(self, **kwargs):
        self.updated.append(kwargs)
        return {"new_affinity": 61.0}


class FakeProgress:
    def __init__(self):
        self.records = []

    def record_chat(self, *args):
        self.records.append(args)
        return {}


class FakeUsage:
    def __init__(self):
        self.records = []

    def record(self, *args):
        self.records.append(args)


class FakeRuntimeSettings:
    def get(self, *_args, **_kwargs):
        return {"model_id": "test-model", "api_key": "key", "base_url": "https://example.invalid"}


class FakeActions:
    def get_active(self, _player_id):
        return []


class FakeWorld:
    def __init__(self):
        self.dialogues = []

    def build_agent_context(self, *_args):
        return "世界状态正常"

    def record_dialogue(self, *args):
        self.dialogues.append(args)


def make_dialogue_service():
    memory = FakeMemory()
    progress = FakeProgress()
    relationship = FakeRelationship()
    usage = FakeUsage()
    world = FakeWorld()
    service = DialogueService(
        llm=FakeLLM(),
        agents={"张三": NPCDialogueAgent("张三", "角色指令")},
        conversation_memory=memory,
        game_progress=progress,
        relationship_manager=relationship,
        runtime_settings=FakeRuntimeSettings(),
        token_usage=usage,
        npc_actions=FakeActions(),
        world_simulation=world,
    )
    return service, memory, progress, relationship, usage, world


def test_dialogue_service_persists_only_after_model_response_completes():
    service, memory, progress, relationship, usage, world = make_dialogue_service()

    assert list(service.stream_chat("张三", "先看看风险", "player")) == ["我会先确认风险。"]
    assert len(memory.prepared) == 1
    assert len(memory.turns) == 1
    assert len(progress.records) == 1
    assert len(relationship.updated) == 1
    assert len(usage.records) == 1
    assert len(world.dialogues) == 1


class FakeAutonomyWorld:
    def __init__(self):
        self.applied = []
        self.started = []
        self.submitted = []

    def get_events(self, *_args):
        return []

    def select_npc_for_autonomy(self, *_args):
        return "张三"

    def get_state(self, _player_id):
        return {"company": {"cash": 1}}

    def build_agent_context(self, *_args):
        return "世界状态正常"

    def apply_autonomous_decision(self, player_id, npc_name, candidate, day):
        self.applied.append((player_id, npc_name, candidate, day))
        return {
            "id": 9,
            "payload": {"chosen_action": "request_meeting", "target": "李四"},
        }

    def record_npc_action_started(self, *args, **kwargs):
        self.started.append((args, kwargs))

    def submit_world_proposal(self, *args):
        self.submitted.append(args)
        return {"id": 10}


class FakeDecisionDialogue:
    def generate_text(self, *_args):
        return json.dumps(
            {
                "chosen_action": "request_meeting",
                "target": "李四",
                "thought_summary": "需要同步风险",
                "expected_outcome": "明确优先级",
                "arguments": {},
                "world_proposal": {
                    "template_id": "scope_pressure",
                    "headline": "需求又长了一截",
                    "summary": "几个要求同时挤进了本周计划。",
                },
            }
        )


class FakeAutonomyActions:
    def __init__(self):
        self.created = []

    def create_go_to_npc(self, *args):
        self.created.append(args)
        return {"id": 27}


def test_autonomy_service_submits_model_candidate_to_world_rules():
    world = FakeAutonomyWorld()
    actions = FakeAutonomyActions()
    service = AutonomyService(
        agents={"张三": NPCDialogueAgent("张三", "角色指令")},
        dialogue_service=FakeDecisionDialogue(),
        npc_actions=actions,
        world_simulation=world,
    )

    service.run_day("player", 2)

    assert len(world.applied) == 1
    assert len(world.submitted) == 1
    assert world.submitted[0][0:2] == ("player", world.applied[0][1])
    assert world.submitted[0][2]["template_id"] == "scope_pressure"
    assert world.submitted[0][3] == 9
    assert actions.created == [("player", "张三", "李四")]
    assert world.started[0][1]["cause_event_id"] == 9


class FakeGate:
    def __init__(self):
        self.required_for = []

    def require_model(self, player_id):
        self.required_for.append(player_id)


class FakeCommandWorld:
    def __init__(self):
        self.advanced = []

    def advance_time(self, player_id):
        self.advanced.append(("time", player_id))
        return {"time_slot": "afternoon"}

    def advance_day(self, player_id):
        self.advanced.append(("day", player_id))
        return {"day": 2}


def test_world_commands_advance_deterministic_time_without_model_gate():
    gate = FakeGate()
    world = FakeCommandWorld()
    service = WorldCommandService(
        dialogue_service=gate,
        npc_actions=FakeActions(),
        world_simulation=world,
    )

    assert service.advance_time("player") == {"time_slot": "afternoon"}
    assert service.advance_day("player") == {"day": 2}
    assert gate.required_for == []
    assert world.advanced == [("time", "player"), ("day", "player")]
