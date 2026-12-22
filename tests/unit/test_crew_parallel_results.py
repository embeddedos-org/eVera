"""What a crew returns for each strategy (vera/brain/crew.py)."""

from __future__ import annotations

import json
from types import SimpleNamespace

from vera.brain.crew import run_crew


def make_brain(plan: list[dict]):
    async def complete(**kwargs):
        return SimpleNamespace(content=json.dumps(plan))

    async def process(text, session_id=None):
        return SimpleNamespace(response=f"<{text.splitlines()[-1].removeprefix('Your task: ')}>")

    return SimpleNamespace(provider_manager=SimpleNamespace(complete=complete), process=process)


def task(id_: str, instruction: str, *deps: str) -> dict:
    return {"id": id_, "agent": "researcher", "instruction": instruction, "depends_on": list(deps)}


async def test_parallel_returns_every_independent_result():
    brain = make_brain([task("1", "weather in Oslo"), task("2", "weather in Rome")])
    response = (await run_crew(brain, "compare", strategy="parallel")).final_response
    assert "<weather in Oslo>" in response
    assert "<weather in Rome>" in response


async def test_parallel_leaves_out_results_a_later_task_used():
    brain = make_brain([task("1", "facts"), task("2", "figures"), task("3", "report", "1", "2")])
    assert (await run_crew(brain, "report", strategy="parallel")).final_response == "<report>"


async def test_sequential_still_returns_the_last_result():
    brain = make_brain([task("1", "facts"), task("2", "report")])
    assert (await run_crew(brain, "report", strategy="sequential")).final_response == "<report>"
