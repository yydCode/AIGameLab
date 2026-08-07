from pathlib import Path

import pytest

from npc_runtime import parse_decision
from simulation_engine import WorldSimulation


SCENARIO = Path(__file__).with_name("scenarios") / "startup_team_v1.json"


def test_research_strategy_runs_to_delayed_customer_feedback(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.record_dialogue(
        "player", "李四", "我们先做用户调研，再开始开发吧", "可以，我先组织访谈并整理需求。"
    )
    assert state["active_strategy"] == "research_first"
    assert state["active_tasks"][0]["kind"] == "user-research"

    for _ in range(7):
        state = simulation.advance_day("player")

    assert state["day"] == 8
    assert state["company"]["product_stage"] == "prototype"
    assert state["company"]["cash"] < 300000
    assert any(task["kind"] == "validated-prototype" for task in state["tasks"])
    feedback = next(
        event for event in simulation.get_events("player", 100)
        if event["event_type"] == "customer_feedback_received"
    )
    assert feedback["cause_event_ids"]


def test_fast_launch_gains_users_then_pays_deterministic_support_cost(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.record_dialogue(
        "player", "李四", "我们先尽快上线，快速发布一个能用的版本。", "可以，先把核心流程做出来。"
    )
    assert state["active_strategy"] == "fast_launch"

    for _ in range(2):
        state = simulation.advance_day("player")
    assert state["day"] == 3
    assert state["company"]["users"] == 80
    assert state["company"]["technical_debt"] == 22
    assert state["company"]["retention"] == 42

    for _ in range(4):
        state = simulation.advance_day("player")
    events = simulation.get_events("player", 100)
    support = next(event for event in events if event["event_type"] == "launch_support_cost")
    assert support["payload"]["effects"]["cash"] == -5000
    assert support["cause_event_ids"]
    assert sum(event["event_type"] == "launch_support_cost" for event in events) == 1
    assert any(
        event["event_type"] == "npc_strategy_reaction" and event["actor"] == "张三"
        for event in events
    )


def test_research_branch_improves_retention_and_team_reactions(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.record_dialogue(
        "player", "李四", "我们先做用户调研，再开始开发吧", "可以，我先组织访谈并整理需求。"
    )
    for _ in range(8):
        state = simulation.advance_day("player")

    events = simulation.get_events("player", 100)
    feedback = next(event for event in events if event["event_type"] == "customer_feedback_received")
    assert feedback["payload"]["strategy"] == "research_first"
    assert feedback["payload"]["effects"]["retention"] > 0
    assert state["company"]["retention"] > 48
    reactions = [event for event in events if event["event_type"] == "npc_strategy_reaction"]
    assert {event["actor"] for event in reactions} >= {"李四", "王五"}


def test_time_periods_advance_without_daily_cost_until_morning(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.get_state("player")
    assert state["time"] == {
        "slot": "morning", "label": "上午", "hour": 9, "is_dark": False,
        "next_slot": "afternoon", "next_label": "下午", "crosses_day": False,
    }

    for expected_slot in ("afternoon", "evening", "night"):
        state = simulation.advance_time("player")
        assert state["day"] == 1
        assert state["time"]["slot"] == expected_slot
        assert state["company"]["cash"] == 300000

    state = simulation.advance_time("player")
    assert state["day"] == 2
    assert state["time"]["slot"] == "morning"
    assert state["company"]["cash"] == 297000
    events = simulation.get_events("player", 50)
    assert sum(event["event_type"] == "time_advanced" for event in events) == 3
    assert all("time_slot" in event["payload"] for event in events)


def test_attention_points_force_a_choice_and_unattended_risk_is_causal(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.get_state("player")
    assert state["attention_points"] == 2
    assert len(state["current_risks"]) == 3
    assert all("unattended" not in risk for risk in state["current_risks"])
    assert all("effects" not in risk for risk in state["current_risks"])

    first_risk = state["current_risks"][0]
    second_risk = state["current_risks"][1]
    state = simulation.resolve_risk(
        "player", first_risk["id"], first_risk["actions"][0]["id"]
    )
    state = simulation.resolve_risk(
        "player", second_risk["id"], second_risk["actions"][0]["id"]
    )
    assert state["attention_points"] == 0
    assert [risk["status"] for risk in state["current_risks"]].count("resolved") == 2

    state = simulation.advance_time("player")
    events = simulation.get_events("player", 100)
    unattended = next(event for event in events if event["event_type"] == "risk_unattended")
    resolved = [event for event in events if event["event_type"] == "risk_resolved"]
    assert unattended["cause_event_ids"]
    assert len(resolved) == 2
    assert state["time"]["slot"] == "afternoon"
    assert state["attention_points"] == 2
    assert len(state["current_risks"]) == 3


def test_risk_cannot_be_resolved_twice_or_with_an_unknown_action(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    risk = simulation.get_state("player")["current_risks"][0]
    simulation.resolve_risk("player", risk["id"], risk["actions"][0]["id"])
    try:
        simulation.resolve_risk("player", risk["id"], risk["actions"][0]["id"])
        assert False, "expected duplicate risk resolution to be rejected"
    except ValueError as exc:
        assert "处理过" in str(exc)
    another_risk = simulation.get_state("player")["current_risks"][1]
    try:
        simulation.resolve_risk("player", another_risk["id"], "invent_outcome")
        assert False, "expected unknown risk action to be rejected"
    except ValueError as exc:
        assert "不可用" in str(exc)


def test_period_actions_are_publicly_limited_and_refresh_each_time_slot(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.get_state("player")
    actions = state["current_period_actions"]
    assert len(actions) == 2
    assert all("effects" not in action and "npc_effects" not in action for action in actions)

    before_morale = state["company"]["team_morale"]
    state = simulation.resolve_period_action("player", actions[0]["id"])
    assert state["current_period_actions"][0]["status"] == "resolved"
    assert state["company"]["team_morale"] > before_morale
    with pytest.raises(ValueError, match="只能执行一项"):
        simulation.resolve_period_action("player", actions[1]["id"])

    state = simulation.advance_time("player")
    assert state["time_slot"] == "afternoon"
    assert len(state["current_period_actions"]) == 2
    assert all(action["status"] == "open" for action in state["current_period_actions"])
    events = simulation.get_events("player", 100)
    action_event = next(event for event in events if event["event_type"] == "period_action_resolved")
    assert action_event["cause_event_ids"]


def test_period_action_progresses_a_public_npc_goal_with_a_causal_event(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    action = next(
        item for item in simulation.get_state("player")["current_period_actions"]
        if item["id"].endswith("set_priorities")
    )
    state = simulation.resolve_period_action("player", action["id"])
    goal = next(
        item for item in state["team_status"]["李四"]["goal_threads"]
        if item["id"] == "align_team"
    )
    assert goal["progress"] == 5
    action_event = next(
        item for item in simulation.get_events("player", 100)
        if item["event_type"] == "period_action_resolved"
    )
    progress_event = next(
        item for item in simulation.get_events("player", 100)
        if item["event_type"] == "npc_goal_progressed" and item["actor"] == "李四"
    )
    assert progress_event["cause_event_ids"] == [action_event["id"]]


def test_engineering_task_completion_advances_goals_and_keeps_private_state_hidden(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.record_dialogue(
        "player", "张三", "请你帮我优化接口代码", "可以，我今天开始处理。"
    )
    simulation.advance_day("player")
    state = simulation.advance_day("player")
    goals = state["team_status"]["张三"]["goal_threads"]
    stable_product = next(item for item in goals if item["id"] == "stable_product")
    control_debt = next(item for item in goals if item["id"] == "control_debt")
    assert stable_product["progress"] == 20
    assert control_debt["progress"] == 10
    assert set(stable_product) == {"id", "description", "progress", "status", "milestone"}
    assert "beliefs" not in state["team_status"]["张三"]
    assert "observations" not in state["team_status"]["张三"]


def test_goal_milestone_is_recorded_once_for_one_causal_progress_event(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.get_state("player")
    cause = simulation.events.list_events("player", 1)[0]
    simulation._progress_goal("player", "张三", "stable_product", 30, "完成一段关键修复", cause["id"])
    simulation._progress_goal("player", "张三", "stable_product", 30, "完成一段关键修复", cause["id"])
    events = simulation.get_events("player", 100)
    milestones = [
        item for item in events
        if item["event_type"] == "npc_goal_milestone_reached"
        and item["payload"]["goal_id"] == "stable_product"
    ]
    assert len(milestones) == 1
    assert milestones[0]["payload"]["threshold"] == 25


def test_goal_milestone_opens_model_free_story_choice_and_resolves_causally(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.get_state("player")
    cause = simulation.events.list_events("player", 1)[0]
    simulation._progress_goal("player", "张三", "stable_product", 30, "完成一段关键修复", cause["id"])
    state = simulation.get_state("player")
    opportunities = [item for item in state["goal_opportunities"] if item["status"] == "open"]
    assert len(opportunities) == 1
    opportunity = opportunities[0]
    assert "effects" not in opportunity
    assert "npc_effects" not in opportunity
    before_debt = state["company"]["technical_debt"]
    choice_id = opportunity["choices"][0]["id"]
    state = simulation.resolve_goal_opportunity("player", opportunity["id"], choice_id)
    resolved = next(item for item in state["goal_opportunities"] if item["id"] == opportunity["id"])
    assert resolved["status"] == "resolved"
    assert state["company"]["technical_debt"] == before_debt - 3
    events = simulation.get_events("player", 100)
    resolution = next(item for item in events if item["event_type"] == "goal_opportunity_resolved")
    opened = next(item for item in events if item["event_type"] == "goal_opportunity_opened")
    assert "effects" not in opened["payload"]["opportunity"]["choices"][0]
    assert "npc_effects" not in opened["payload"]["opportunity"]["choices"][0]
    assert resolution["cause_event_ids"] == opened["cause_event_ids"]
    assert any(
        item["event_type"] == "npc_goal_progressed" and item["cause_event_ids"] == [resolution["id"]]
        for item in events
    )


def test_team_climate_is_derived_and_changes_period_action_consequences(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    initial = simulation.get_state("player")
    assert initial["team_climate"]["id"] == "forming"
    raw = simulation.events.get_state("player")
    raw["company"]["team_morale"] = 70
    for npc in raw["npc_states"].values():
        npc["energy"] = 40
        npc["stress"] = 20
    simulation.events.save_state("player", raw)
    state = simulation.get_state("player")
    assert state["team_climate"]["id"] == "fatigued_support"
    action = next(
        item for item in state["current_period_actions"]
        if item["id"].endswith("set_priorities")
    )
    # Current period is still morning; the restorative modifier is tested in the reducer
    # through a refreshed evening board below.
    simulation.advance_time("player")
    simulation.advance_time("player")
    state = simulation.advance_time("player")
    rest_action = next(
        item for item in state["current_period_actions"]
        if item["id"].endswith("close_for_rest")
    )
    before = simulation.events.get_state("player")
    simulation.resolve_period_action("player", rest_action["id"])
    after = simulation.events.get_state("player")
    assert after["company"]["team_morale"] == before["company"]["team_morale"] + 4


def test_night_push_advances_work_but_exhausts_the_team(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    for _ in range(3):
        state = simulation.advance_time("player")
    assert state["time_slot"] == "night"
    action = next(
        item for item in state["current_period_actions"]
        if item["id"].endswith("last_push")
    )
    raw_before = simulation.events.get_state("player")
    zhang_energy = raw_before["npc_states"]["张三"]["energy"]
    progress = raw_before["company"]["project_progress"]
    technical_debt = raw_before["company"]["technical_debt"]

    simulation.resolve_period_action("player", action["id"])
    raw_after = simulation.events.get_state("player")
    assert raw_after["company"]["project_progress"] == progress + 7
    assert raw_after["company"]["technical_debt"] == technical_debt + 4
    assert raw_after["npc_states"]["张三"]["energy"] == zhang_energy - 8


def test_dialogue_and_agent_context_include_current_period(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    for _ in range(3):
        simulation.advance_time("player")
    simulation.record_dialogue("player", "张三", "还在忙吗", "这个接口还差最后一点。")

    context = simulation.build_agent_context("player", "张三")
    assert "深夜 23:00" in context
    dialogue = next(
        event for event in simulation.get_events("player", 20)
        if event["event_type"] == "dialogue_completed"
    )
    assert dialogue["payload"]["time_slot"] == "night"


def test_rejected_strategy_does_not_create_a_task(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.record_dialogue(
        "player", "李四", "我们尽快上线", "我不同意，风险太大，先别这样做。"
    )
    assert state["active_strategy"] is None
    assert state["tasks"] == []
    event_types = [event["event_type"] for event in simulation.get_events("player")]
    assert "proposal_rejected" in event_types


def test_npc_action_callbacks_are_idempotent(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.record_npc_action_started("player", 7, "王五", "张三")
    simulation.record_npc_action_started("player", 7, "王五", "张三")
    simulation.record_npc_meeting_completed("player", 7, "王五", "张三")
    simulation.record_npc_meeting_completed("player", 7, "王五", "张三")
    events = simulation.get_events("player", 100)
    assert sum(event["event_type"] == "npc_action_started" for event in events) == 1
    assert sum(event["event_type"] == "npc_meeting_completed" for event in events) == 1
    assert simulation.get_state("player")["company"]["project_progress"] == 3


def test_existing_world_is_migrated_without_resetting_progress(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.advance_day("player")
    state = simulation.events.get_state("player")
    state.pop("policies")
    state.pop("pending_policies")
    state.pop("latest_autonomous_decision")
    state.pop("npc_states")
    state.pop("relationships")
    state.pop("time_slot")
    simulation.events.save_state("player", state)

    migrated = simulation.get_state("player")

    assert migrated["day"] == 2
    assert migrated["policies"] == []
    assert migrated["pending_policies"] == []
    assert migrated["latest_autonomous_decision"] is None
    assert migrated["time"]["slot"] == "morning"
    assert set(migrated["team_status"]) == {"张三", "李四", "王五"}


def test_accepted_commitment_creates_one_task(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.record_dialogue(
        "player", "张三", "请你帮我优化一下接口代码", "可以，我今天开始处理。"
    )
    assert len(state["active_tasks"]) == 1
    assert state["active_tasks"][0]["owner"] == "张三"
    events = simulation.get_events("player", 100)
    assert sum(event["event_type"] == "commitment_made" for event in events) == 1
    assert sum(event["event_type"] == "task_created" for event in events) == 1


def test_commitment_board_exposes_a_public_contract_without_npc_private_state(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.record_dialogue(
        "player", "张三", "请你帮我优化一下接口代码", "可以，我今天开始处理。"
    )

    assert len(state["commitment_board"]) == 1
    commitment = state["commitment_board"][0]
    assert commitment["owner"] == "张三"
    assert commitment["scope"] == "处理工程开发事项"
    assert commitment["status"] == "active"
    assert commitment["created_day"] == 1
    assert commitment["due_day"] == 3
    assert commitment["source_event_id"]
    assert "npc_states" not in state


def test_rejected_commitment_does_not_create_task(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.record_dialogue(
        "player", "王五", "请你负责这个界面设计", "不行，我现在无法接下。"
    )
    assert state["tasks"] == []
    assert any(
        event["event_type"] == "commitment_rejected"
        for event in simulation.get_events("player", 100)
    )


def test_policy_vote_activates_policy_and_effect_is_once_per_day(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.record_dialogue(
        "player", "张三", "以后每次上线必须代码审查", "同意，这能控制质量风险。"
    )
    assert len(state["pending_policies"]) == 1
    assert state["policies"] == []

    state = simulation.advance_day("player")
    assert state["pending_policies"] == []
    assert state["policies"][0]["id"] == "quality_gate"
    debt_before = state["company"]["technical_debt"]

    state = simulation.advance_day("player")
    debt_after = state["company"]["technical_debt"]
    assert debt_after == debt_before - 2
    simulation._apply_daily_policy_effects("player", state["day"])
    assert simulation.get_state("player")["company"]["technical_debt"] == debt_after
    effects = [
        event for event in simulation.get_events("player", 100)
        if event["event_type"] == "policy_effect_applied"
    ]
    assert len(effects) == 1
    assert effects[0]["cause_event_ids"]


def test_duplicate_policy_proposal_stays_single(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    for _ in range(2):
        state = simulation.record_dialogue(
            "player", "李四", "我们规定每天同步一次进度", "可以，我支持。"
        )
    assert len(state["pending_policies"]) == 1
    assert sum(
        event["event_type"] == "policy_proposed"
        for event in simulation.get_events("player", 100)
    ) == 1


def test_invalid_autonomous_json_and_action_do_not_mutate_world(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    before = simulation.get_state("player")
    assert parse_decision("not json") is None
    event = simulation.apply_autonomous_decision(
        "player", "张三",
        {
            "thought_summary": "想直接改钱",
            "chosen_action": "set_cash",
            "target": None,
            "arguments": {"cash": 999999},
            "expected_outcome": "公司变有钱",
        },
        before["day"],
    )
    after = simulation.get_state("player")
    assert event is None
    assert after["version"] == before["version"]
    assert after["company"] == before["company"]


def test_model_world_proposal_is_rule_bound_public_and_causal(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    decision = simulation.apply_autonomous_decision(
        "player", "张三",
        {
            "thought_summary": "先休息一下再判断",
            "chosen_action": "rest",
            "target": None,
            "arguments": {},
            "expected_outcome": "恢复精力",
            "goal_id": "stable_product",
        },
        1,
    )
    candidate = {
        "template_id": "scope_pressure",
        "headline": "白板上的需求又长了一截",
        "summary": "几个看似只需顺手完成的小要求同时挤进了本周计划。",
        "effects": {"cash": 999999},
    }
    opened = simulation.submit_world_proposal("player", "张三", candidate, decision["id"])
    assert opened is not None
    assert simulation.submit_world_proposal("player", "张三", candidate, decision["id"]) is None

    state = simulation.get_state("player")
    opportunity = state["world_opportunities"][0]
    assert opportunity["status"] == "open"
    assert all("effects" not in choice for choice in opportunity["choices"])
    opened_public = next(
        event for event in simulation.get_events("player", 100)
        if event["event_type"] == "world_opportunity_opened"
    )
    assert "effects" not in opened_public["payload"]["opportunity"]["choices"][0]
    assert opened_public["cause_event_ids"] == [decision["id"]]

    before = state["company"]
    state = simulation.resolve_world_opportunity("player", opportunity["id"], "reduce_scope")
    assert state["world_opportunities"][0]["status"] == "resolved"
    assert state["company"]["technical_debt"] == before["technical_debt"] - 3
    assert state["company"]["cash"] == before["cash"]
    resolved = next(
        event for event in simulation.get_events("player", 100)
        if event["event_type"] == "world_opportunity_resolved"
    )
    assert resolved["cause_event_ids"] == [decision["id"]]


def test_valid_autonomous_work_is_causal_and_idempotent(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.record_dialogue(
        "player", "张三", "请你帮我开发这个接口", "可以，我来做。"
    )
    state = simulation.advance_day("player")
    candidate = {
        "thought_summary": "接口任务需要继续推进",
        "chosen_action": "work_on_task",
        "target": None,
        "arguments": {},
        "expected_outcome": "完成更多开发工作",
    }
    event = simulation.apply_autonomous_decision("player", "张三", candidate, state["day"])
    progress = simulation.get_state("player")["company"]["project_progress"]
    simulation.apply_autonomous_decision("player", "张三", candidate, state["day"])
    assert simulation.get_state("player")["company"]["project_progress"] == progress
    work = next(
        item for item in simulation.get_events("player", 100)
        if item["event_type"] == "npc_focused_work"
    )
    assert work["cause_event_ids"] == [event["id"]]


def test_rule_engine_can_simulate_30_days_without_llm(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    for _ in range(30):
        state = simulation.advance_day("player")
    assert state["day"] == 31
    assert state["company"]["cash"] == 210000
    assert state["company"]["status"] == "operating"


def test_weekly_review_is_public_and_recorded_once_on_day_seven(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    for _ in range(6):
        state = simulation.advance_day("player")

    assert state["day"] == 7
    review = state["latest_weekly_review"]
    assert review["id"] == "week-1"
    assert review["week"] == 1
    assert review["day"] == 7
    assert set(review["metrics"]) == {
        "cash", "project_progress", "direction_confidence", "team_morale", "technical_debt",
    }
    reviews = [
        event for event in simulation.get_events("player", 200)
        if event["event_type"] == "weekly_review_recorded"
    ]
    assert len(reviews) == 1
    assert reviews[0]["payload"]["review"] == review


def test_day_fourteen_creates_one_deterministic_ending_and_locks_player_time(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    for _ in range(13):
        state = simulation.advance_day("player")

    assert state["day"] == 14
    ending = state["ending"]
    assert ending["day"] == 14
    assert ending["id"] == "unfinished_alive"
    ending_events = [
        event for event in simulation.get_events("player", 200)
        if event["event_type"] == "campaign_ended"
    ]
    assert len(ending_events) == 1
    assert ending_events[0]["payload"]["ending"] == ending

    before = simulation.get_state("player")
    after = simulation.advance_time("player")
    assert after["version"] == before["version"]
    assert after["day"] == before["day"]

    simulation.advance_day("player")
    ending_events = [
        event for event in simulation.get_events("player", 200)
        if event["event_type"] == "campaign_ended"
    ]
    assert len(ending_events) == 1


def test_cash_failure_creates_runway_ending_immediately(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    setup_event = simulation._commit(
        "player", "test_setup", "system", ["团队"], {"summary": "测试现金耗尽"},
    )
    raw = simulation.events.get_state("player")
    raw["company"]["cash"] = 0
    simulation.events.save_state("player", raw)

    simulation._derive_company_status("player", setup_event["id"])
    state = simulation.get_state("player")
    assert state["company"]["status"] == "failed"
    assert state["ending"]["id"] == "runway_collapsed"
    assert state["ending"]["key_event_ids"] == [setup_event["id"]]


def test_private_observations_and_beliefs_do_not_cross_npc_boundaries(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.record_dialogue(
        "player", "张三", "我只和你讨论这次代码结构", "好，我先记录这个背景。"
    )
    raw = simulation.events.get_state("player")
    assert any("玩家与张三" in item["summary"] for item in raw["npc_states"]["张三"]["observations"])
    assert not any("玩家与张三" in item["summary"] for item in raw["npc_states"]["李四"]["observations"])

    zhang_context = simulation.build_agent_context("player", "张三")
    li_context = simulation.build_agent_context("player", "李四")
    assert "基础质量不稳定" in zhang_context
    assert "基础质量不稳定" not in li_context
    public = simulation.get_state("player")
    assert "npc_states" not in public
    assert "relationships" not in public


def test_commitment_updates_workload_and_is_fulfilled_by_task(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.record_dialogue(
        "player", "张三", "请你帮我开发这个接口", "可以，我来完成。"
    )
    raw = simulation.events.get_state("player")
    assert raw["npc_states"]["张三"]["workload"] == 18
    assert raw["npc_states"]["李四"]["workload"] == 0
    assert raw["npc_states"]["张三"]["commitments"][0]["status"] == "active"

    simulation.advance_day("player")
    simulation.advance_day("player")
    raw = simulation.events.get_state("player")
    commitment = raw["npc_states"]["张三"]["commitments"][0]
    assert commitment["status"] == "fulfilled"
    relation = raw["relationships"]["player|张三"]
    assert relation["trust"] > 55
    assert relation["respect"] > 55


def test_commitment_delay_updates_public_contract_and_pending_settlement(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.record_dialogue(
        "player", "张三", "请你帮我开发这个接口", "可以，我来完成。"
    )
    before = simulation.get_state("player")
    commitment = before["commitment_board"][0]
    task = before["active_tasks"][0]

    state = simulation.renegotiate_commitment(
        "player", commitment["id"], "delay_one_day"
    )
    revised = state["commitment_board"][0]
    assert revised["due_day"] == commitment["due_day"] + 1
    assert revised["renegotiation_count"] == 1
    assert state["active_tasks"][0]["due_day"] == task["due_day"] + 1
    assert state["company"]["reputation"] == before["company"]["reputation"] - 1

    simulation.advance_day("player")
    simulation.advance_day("player")
    raw = simulation.events.get_state("player")
    assert raw["tasks"][0]["status"] == "active"
    simulation.advance_day("player")
    raw = simulation.events.get_state("player")
    assert raw["tasks"][0]["status"] == "completed"
    event = next(
        item for item in simulation.get_events("player", 50)
        if item["event_type"] == "commitment_renegotiated"
    )
    assert event["cause_event_ids"]


def test_commitment_scope_reduction_revises_future_effects(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.record_dialogue(
        "player", "张三", "请你帮我开发这个接口", "可以，我来完成。"
    )
    commitment = simulation.get_state("player")["commitment_board"][0]

    state = simulation.renegotiate_commitment(
        "player", commitment["id"], "reduce_scope"
    )
    revised = state["commitment_board"][0]
    assert "仅核心部分" in revised["scope"]
    pending = next(
        effect for effect in simulation.events.due_effects("player", 100)
        if effect["payload"].get("task_id") == state["active_tasks"][0]["id"]
    )
    assert pending["payload"]["effects"] == {
        "project_progress": 4,
        "technical_debt": -1,
    }


def test_commitment_renegotiation_rejects_invalid_or_exhausted_requests(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.record_dialogue(
        "player", "张三", "请你帮我开发这个接口", "可以，我来完成。"
    )
    commitment_id = simulation.get_state("player")["commitment_board"][0]["id"]
    with pytest.raises(ValueError, match="暂不可用"):
        simulation.renegotiate_commitment("player", commitment_id, "replace_owner")
    simulation.renegotiate_commitment("player", commitment_id, "delay_one_day")
    simulation.renegotiate_commitment("player", commitment_id, "reduce_scope")
    with pytest.raises(ValueError, match="协商过两次"):
        simulation.renegotiate_commitment("player", commitment_id, "delay_one_day")


def test_commitment_reassignment_moves_task_and_its_pending_settlement(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.record_dialogue(
        "player", "李四", "请你调研用户需求", "可以，我会安排访谈并整理结论。"
    )
    commitment = state["commitment_board"][0]
    assert commitment["owner"] == "李四"
    assert commitment["reassignment_options"] == ["王五"]

    state = simulation.renegotiate_commitment(
        "player", commitment["id"], "reassign:王五"
    )
    reassigned = state["commitment_board"][0]
    assert reassigned["owner"] == "王五"
    assert reassigned["renegotiation_count"] == 1
    assert state["active_tasks"][0]["owner"] == "王五"
    pending = next(effect for effect in simulation.events.due_effects("player", 100)
                   if effect["payload"].get("task_id") == state["active_tasks"][0]["id"])
    assert pending["actor"] == "王五"


def test_commitment_cancellation_removes_pending_completion_with_visible_cost(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    state = simulation.record_dialogue(
        "player", "张三", "请你帮我开发这个接口", "可以，我来完成。"
    )
    commitment = state["commitment_board"][0]
    reputation = state["company"]["reputation"]

    state = simulation.renegotiate_commitment("player", commitment["id"], "cancel")
    assert state["active_tasks"] == []
    assert state["commitment_board"][0]["status"] == "cancelled"
    assert state["company"]["reputation"] == reputation - 3
    simulation.advance_day("player")
    simulation.advance_day("player")
    simulation.advance_day("player")
    assert not any(event["event_type"] == "task_completed" for event in simulation.get_events("player", 100))


def test_collaboration_changes_only_the_participants_relationship(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.record_npc_action_started("player", 9, "张三", "王五")
    simulation.record_npc_meeting_completed("player", 9, "张三", "王五")
    raw = simulation.events.get_state("player")
    assert raw["relationships"]["张三|王五"]["trust"] == 58
    assert raw["relationships"]["张三|李四"]["trust"] == 55


def test_low_energy_npc_cannot_choose_focused_work(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    simulation.record_dialogue(
        "player", "张三", "请你帮我开发这个接口", "可以，我来完成。"
    )
    raw = simulation.events.get_state("player")
    raw["npc_states"]["张三"]["energy"] = 10
    simulation.events.save_state("player", raw)
    before = simulation.get_state("player")["version"]
    event = simulation.apply_autonomous_decision(
        "player", "张三",
        {
            "thought_summary": "继续推进接口",
            "chosen_action": "work_on_task",
            "target": None,
            "arguments": {},
            "expected_outcome": "推进任务",
            "goal_id": "stable_product",
        },
        1,
    )
    assert event is None
    assert simulation.get_state("player")["version"] == before


def test_fourteen_days_autonomy_is_fair_role_specific_and_causal(tmp_path):
    simulation = WorldSimulation(SCENARIO, tmp_path / "world.db")
    decisions = []
    action_id = 100
    for _ in range(14):
        state = simulation.advance_day("player")
        npc_name = simulation.select_npc_for_autonomy("player", state["day"])
        candidate = simulation.rule_based_decision("player", npc_name)
        event = simulation.apply_autonomous_decision(
            "player", npc_name, candidate, state["day"]
        )
        decisions.append((npc_name, candidate["chosen_action"], candidate.get("arguments", {})))
        if candidate["chosen_action"] == "request_meeting":
            action_id += 1
            simulation.record_npc_action_started(
                "player", action_id, npc_name, candidate["target"], event["id"]
            )
            simulation.record_npc_meeting_completed(
                "player", action_id, npc_name, candidate["target"]
            )

    actors = [name for name, _, _ in decisions]
    assert all(actors.count(name) >= 4 for name in ("张三", "李四", "王五"))
    proposed = {
        name: arguments["policy_id"]
        for name, action, arguments in decisions if action == "propose_policy"
    }
    assert proposed == {
        "张三": "quality_gate",
        "李四": "user_validation",
        "王五": "sustainable_pace",
    }
    events = simulation.get_events("player", 200)
    autonomous = [event for event in events if event["event_type"] == "npc_autonomous_decision"]
    assert len(autonomous) == 14
    assert all(event["cause_event_ids"] for event in autonomous)
