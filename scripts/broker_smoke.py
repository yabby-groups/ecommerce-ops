"""Visible Chrome acceptance with three independent stdio adapters."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import json
import re
import sys
import time

from ecommerce_ops import broker
from ecommerce_ops.local import RUN, save
from scripts.smoke import client


def call(request, tool, error=False, **arguments):
    return request("tools/call", {"name": tool, "arguments": arguments}, allow_error=error)


def run(profile):
    started = time.monotonic()
    with ExitStack() as stack:
        clients = [stack.enter_context(client(profile=profile)) for _ in range(3)]
        connection_seconds = time.monotonic() - started
        pages = [call(request, "new_page")["structuredContent"]["pageId"] for request in clients]
        handles = []
        for request, page in zip(clients, pages):
            snapshot = call(request, "take_snapshot", pageId=page)["structuredContent"]["snapshot"]
            handles.append(re.search(r'uid=(\S+) textbox "Shared sample"', snapshot)[1])
        for index, request in enumerate(clients):
            other = (index + 1) % 3
            for tool in ("take_snapshot", "navigate_page", "close_page"):
                assert "error" in call(request, tool, True, pageId=pages[other])
            assert "error" in call(request, "fill", True, pageId=pages[index], uid=handles[other], value="wrong")
        started = time.monotonic()

        def exercise(index):
            request, page = clients[index], pages[index]
            for round_index in range(6):
                value = f"client-{index}-round-{round_index}"
                snapshot = call(request, "take_snapshot", pageId=page)["structuredContent"]["snapshot"]
                field = re.search(r'uid=(\S+) textbox "Shared sample"', snapshot)[1]
                call(request, "fill", pageId=page, uid=field, value=value)
                snapshot = call(request, "take_snapshot", pageId=page)["structuredContent"]["snapshot"]
                button = re.search(r'uid=(\S+) button "Save sample"', snapshot)[1]
                call(request, "click", pageId=page, uid=button)
                call(request, "navigate_page", pageId=page)
                snapshot = call(request, "take_snapshot", pageId=page)["structuredContent"]["snapshot"]
                assert value in snapshot
            assert call(request, "take_screenshot", pageId=page)["content"][0]["mimeType"] == "image/png"
            assert [entry["id"] for entry in call(request, "list_pages")["structuredContent"]["pages"]] == [page]

        with ThreadPoolExecutor(3) as pool:
            list(pool.map(exercise, range(3)))
        exercise_seconds = time.monotonic() - started
        status = broker.rpc(profile, "status")
        broker.rpc(profile, "takeover", page=pages[0])
        assert "error" in call(clients[0], "take_snapshot", True, pageId=pages[0])
        broker.rpc(profile, "release", page=pages[0])
        broker.rpc(profile, "pause")
        try:
            assert "error" in call(clients[1], "take_snapshot", True, pageId=pages[1])
        finally:
            broker.rpc(profile, "resume")
    with client(profile=profile) as request:
        assert not call(request, "list_pages")["structuredContent"]["pages"]
        page = call(request, "new_page")["structuredContent"]["pageId"]
        call(request, "close_page", pageId=page)
    report = {"result": "PASS", "independent_clients": 3, "mixed_operations": 114,
              "connection_seconds": round(connection_seconds, 3),
              "exercise_seconds": round(exercise_seconds, 3), "broker_rss_bytes": status["rss_bytes"],
              "chrome_pid": status["chrome_pid"], "backend_pid": status["backend_pid"],
              "human_same_screen": "UNKNOWN", "real_platform": "UNKNOWN"}
    save(RUN / "logs/broker-smoke.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
