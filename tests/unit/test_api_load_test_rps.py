"""api_load_test must report requests per second for the whole run.

The tool sends its requests in batches of `concurrency` at the same time.
Its `rps` figure was the number of answers divided by the SUM of the single
request times, which is 1 / average latency whatever the concurrency.

httpx and the clock are replaced by stand-ins: no network, no real waiting,
and the figures do not depend on how fast the machine is.
"""

from __future__ import annotations

import asyncio

import httpx
import pytest

from vera.brain.agents import api_agent
from vera.brain.agents.api_agent import APILoadTestTool

URL = "http://load-test.invalid/health"


class FakeClock:
    """Stands in for the `time` module inside api_agent."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.wall = 1_800_000_000.0

    def perf_counter(self) -> float:
        return self.now

    def time(self) -> float:
        """The system clock, being set back an hour between any two readings."""
        self.wall -= 3600
        return self.wall


class FakeServer:
    """Answers request i after latencies[i % len(latencies)] seconds of fake time.

    Requests that are started together finish together: each one notes the
    time it started, lets the rest of its batch start, and then moves the
    clock to its own finishing time unless the clock is already past it.
    A request whose number is in `failing` raises instead of answering.
    """

    def __init__(self, clock: FakeClock, latencies: list[float], failing: frozenset[int] = frozenset()) -> None:
        self.clock = clock
        self.latencies = latencies
        self.failing = failing
        self.started = 0
        self.calls: list[tuple[str, str]] = []

    async def request(self, method: str, url: str) -> object:
        number = self.started
        self.started += 1
        self.calls.append((method, url))
        begun = self.clock.now
        await asyncio.sleep(0)
        self.clock.now = max(self.clock.now, begun + self.latencies[number % len(self.latencies)])
        if number in self.failing:
            raise httpx.ConnectError("stand-in failure")
        return object()


@pytest.fixture
def clock(monkeypatch) -> FakeClock:
    fake = FakeClock()
    monkeypatch.setattr(api_agent, "time", fake)
    return fake


def serve(monkeypatch, clock: FakeClock, latencies: list[float], failing: frozenset[int] = frozenset()) -> FakeServer:
    """Make every httpx.AsyncClient the tool opens talk to one FakeServer."""
    server = FakeServer(clock, latencies, failing)

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> FakeClient:
            return self

        async def __aexit__(self, *exc) -> bool:
            return False

        async def request(self, method: str, url: str) -> object:
            return await server.request(method, url)

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)
    return server


async def test_one_at_a_time_reports_one_over_latency(monkeypatch, clock):
    """Control: with concurrency 1 the old and the new figure agree."""
    server = serve(monkeypatch, clock, [0.25])

    result = await APILoadTestTool().execute(url=URL, requests=8, concurrency=1)

    assert server.started == 8
    assert result["status"] == "success"
    assert result["successful"] == 8
    assert result["rps"] == 4.0


async def test_four_at_a_time_is_four_times_the_rate(monkeypatch, clock):
    """8 answers of 0.25 s, 4 at a time: two batches, 0.5 s, 16 per second."""
    server = serve(monkeypatch, clock, [0.25])

    result = await APILoadTestTool().execute(url=URL, requests=8, concurrency=4)

    assert server.started == 8
    assert clock.now == 1000.5
    assert result["successful"] == 8
    assert result["rps"] == 16.0


@pytest.mark.parametrize(
    ("concurrency", "expected_rps"),
    [(1, 4.0), (2, 8.0), (4, 16.0), (8, 32.0), (16, 64.0)],
)
async def test_rate_grows_with_concurrency(monkeypatch, clock, concurrency, expected_rps):
    """The same server, 16 requests: more at a time means more per second."""
    serve(monkeypatch, clock, [0.25])

    result = await APILoadTestTool().execute(url=URL, requests=16, concurrency=concurrency)

    assert result["successful"] == 16
    assert result["avg_ms"] == 250.0
    assert result["rps"] == expected_rps


async def test_default_concurrency_is_counted(monkeypatch, clock):
    """Defaults: 10 requests, 5 at a time: two batches of 0.25 s, 20 per second."""
    server = serve(monkeypatch, clock, [0.25])

    result = await APILoadTestTool().execute(url=URL)

    assert server.started == 10
    assert result["total_requests"] == 10
    assert result["rps"] == 20.0


async def test_slowest_request_of_a_batch_sets_its_length(monkeypatch, clock):
    """Two at a time, 0.125 s and 0.375 s: each batch lasts 0.375 s."""
    serve(monkeypatch, clock, [0.125, 0.375])

    result = await APILoadTestTool().execute(url=URL, requests=4, concurrency=2)

    assert clock.now == 1000.75
    assert result["successful"] == 4
    # The latency figures are the single request times, as before.
    assert result["avg_ms"] == 250.0
    assert result["min_ms"] == 125.0
    assert result["max_ms"] == 375.0
    # 4 answers in 0.75 s.
    assert result["rps"] == 5.33


async def test_failed_requests_are_not_counted_as_answers(monkeypatch, clock):
    """8 requests, 4 at a time, 2 of the first batch fail: 6 answers in 0.5 s."""
    serve(monkeypatch, clock, [0.25], failing=frozenset({1, 2}))

    result = await APILoadTestTool().execute(url=URL, requests=8, concurrency=4)

    assert result["status"] == "success"
    assert result["total_requests"] == 8
    assert result["successful"] == 6
    assert result["errors"] == 2
    assert result["rps"] == 12.0


async def test_answers_that_take_no_time_report_zero(monkeypatch, clock):
    """Control: no division by zero when the clock does not move."""
    serve(monkeypatch, clock, [0.0])

    result = await APILoadTestTool().execute(url=URL, requests=4, concurrency=2)

    assert result["status"] == "success"
    assert result["successful"] == 4
    assert result["rps"] == 0


async def test_all_requests_failing_is_still_an_error(monkeypatch, clock):
    """Control: unchanged result when nothing answers."""
    serve(monkeypatch, clock, [0.25], failing=frozenset(range(4)))

    result = await APILoadTestTool().execute(url=URL, requests=4, concurrency=2)

    assert result == {"status": "error", "message": "All requests failed"}


async def test_system_clock_change_does_not_matter(monkeypatch, clock):
    """The system clock goes back during the run; the figures stay right."""
    serve(monkeypatch, clock, [0.25])

    result = await APILoadTestTool().execute(url=URL, requests=8, concurrency=4)

    assert result["avg_ms"] == 250.0
    assert result["rps"] == 16.0


async def test_method_and_url_reach_the_client(monkeypatch, clock):
    """Control: the request itself is sent as before."""
    server = serve(monkeypatch, clock, [0.25])

    await APILoadTestTool().execute(url=URL, method="POST", requests=3, concurrency=3)

    assert server.calls == [("POST", URL)] * 3
