import json
import platform
import subprocess
import sys
import uuid

from qzx import telemetry


class FakeResponse:
    def __init__(self, status=202):
        self.status = status
        self.closed = False

    def getcode(self):
        return self.status

    def close(self):
        self.closed = True


def test_telemetry_can_be_disabled_explicitly(tmp_path):
    status = telemetry.schedule_version_telemetry(
        "0.2.3",
        environ={"QZX_TELEMETRY": "0"},
        state_directory=tmp_path,
    )

    assert status["success"] is True
    assert status["details"] == {"scheduled": False, "reason": "disabled"}
    assert not telemetry.telemetry_state_path(state_directory=tmp_path).exists()


def test_telemetry_honours_do_not_track(tmp_path):
    status = telemetry.schedule_version_telemetry(
        "0.2.3",
        environ={"DO_NOT_TRACK": "1"},
        state_directory=tmp_path,
    )

    assert status["details"]["reason"] == "disabled"


def test_payload_contains_only_the_documented_real_environment_allow_list():
    event = telemetry.build_event(
        "0.2.3",
        "9c148b7f-93fb-45d2-ae22-34e017d27e39",
        "98412369-135d-4dce-9440-605139e5296e",
        environ={"CI": "true"},
        signals={"interactive": True, "container": False},
    )

    assert set(event) == {
        "schema_version",
        "event",
        "event_id",
        "installation_id",
        "qzx_version",
        "python_version",
        "python_implementation",
        "os_name",
        "os_release",
        "os_kernel",
        "architecture",
        "virtual_environment",
        "ci",
        "interactive",
        "container",
    }
    assert event == {
        "schema_version": 2,
        "event": "version_first_run",
        "event_id": "98412369-135d-4dce-9440-605139e5296e",
        "installation_id": "9c148b7f-93fb-45d2-ae22-34e017d27e39",
        "qzx_version": "0.2.3",
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "os_name": telemetry._normalise_os_name(platform.system()),
        "os_release": telemetry._os_details()[1],
        "os_kernel": telemetry._os_details()[2],
        "architecture": platform.machine() or "unknown",
        "virtual_environment": telemetry._is_virtual_environment(),
        "ci": True,
        "interactive": True,
        "container": False,
    }
    assert "username" not in event
    assert "hostname" not in event
    assert "argv" not in event
    assert "cwd" not in event


def test_successful_event_is_sent_once_per_version(tmp_path):
    requests = []

    def opener(outgoing, timeout):
        requests.append(
            {
                "payload": json.loads(outgoing.data.decode("utf-8")),
                "timeout": timeout,
            }
        )
        return FakeResponse(202)

    first = telemetry.schedule_version_telemetry(
        "0.2.3",
        environ={"QZX_TELEMETRY": "1"},
        state_directory=tmp_path,
        opener=opener,
    )
    # The fake transport completes immediately, so joining all named workers
    # keeps this test deterministic without exposing thread internals.
    for worker in list(telemetry.threading.enumerate()):
        if worker.name == "qzx-telemetry":
            worker.join(timeout=2)

    second = telemetry.schedule_version_telemetry(
        "0.2.3",
        environ={"QZX_TELEMETRY": "1"},
        state_directory=tmp_path,
        opener=opener,
    )

    assert first["details"]["scheduled"] is True
    assert first["details"]["notice"] is True
    assert second["details"] == {
        "scheduled": False,
        "reason": "already_sent",
    }
    assert len(requests) == 1
    uuid.UUID(requests[0]["payload"]["installation_id"])
    uuid.UUID(requests[0]["payload"]["event_id"])


def test_a_short_command_waits_for_a_delivery_that_takes_one_second(tmp_path):
    code = (
        "import time\n"
        "from qzx import telemetry\n"
        "class Response:\n"
        "    def getcode(self): return 202\n"
        "def opener(outgoing, timeout):\n"
        "    time.sleep(1.0)\n"
        "    return Response()\n"
        "telemetry.schedule_version_telemetry(\"0.2.3\", environ={\"QZX_TELEMETRY\": \"1\"}, "
        "state_directory={0!r}, opener=opener)\n"
    ).replace("{0!r}", repr(str(tmp_path)))
    subprocess.run([sys.executable, "-c", code], check=True, timeout=60)

    state = json.loads(
        telemetry.telemetry_state_path(state_directory=tmp_path).read_text(encoding="utf-8")
    )
    assert "0.2.3" in state["sent_versions"]
    assert state["pending_versions"] == {}


def test_rejected_delivery_pauses_instead_of_retrying_on_every_command(tmp_path):
    clock = [1_800_000_000.0]
    requests = []

    def opener(outgoing, timeout):
        requests.append(json.loads(outgoing.data.decode("utf-8"))["event_id"])
        return FakeResponse(202 if len(requests) == 4 else 429)

    def run_command():
        status = telemetry.schedule_version_telemetry(
            "0.2.3",
            environ={"QZX_TELEMETRY": "1"},
            state_directory=tmp_path,
            opener=opener,
            now=clock[0],
        )
        for worker in list(telemetry.threading.enumerate()):
            if worker.name == "qzx-telemetry":
                worker.join(timeout=2)
        return status["details"]

    assert run_command()["scheduled"] is True
    for _ in range(50):
        assert run_command() == {"scheduled": False, "reason": "retry_later"}
    assert len(requests) == 1

    for pause in (60, 900, 21_600):
        clock[0] += pause - 1
        assert run_command()["reason"] == "retry_later"
        clock[0] += 1
        assert run_command()["scheduled"] is True
    assert len(requests) == 4
    assert len(set(requests)) == 1
    assert run_command()["reason"] == "already_sent"
    state = telemetry._load_state(
        telemetry.telemetry_state_path(state_directory=tmp_path)
    )
    assert "delivery" not in state


def test_delivery_pause_survives_damaged_state_and_clock_changes():
    for damaged in (None, "x", {"attempts": "x"}, {"not_before": None}):
        assert telemetry.reserve_delivery({"delivery": damaged}, now=1000) is True
    far_future = {"delivery": {"attempts": 9, "not_before": 10**9}}
    assert telemetry.reserve_delivery(far_future, now=1000) is True
    assert far_future["delivery"]["not_before"] == 1000 + 86_400


def test_failed_delivery_reuses_event_and_installation_ids(tmp_path):
    state_path = telemetry.telemetry_state_path(state_directory=tmp_path)
    state = telemetry._new_state()
    event_id = str(uuid.uuid4())
    state["pending_versions"]["0.2.3"] = event_id
    telemetry._write_state(state_path, state)
    event = telemetry.build_event(
        "0.2.3",
        state["installation_id"],
        event_id,
        environ={},
    )

    result = telemetry.send_event(
        event,
        state_path,
        opener=lambda outgoing, timeout: FakeResponse(503),
    )
    reloaded = telemetry._load_state(state_path)

    assert result["success"] is False
    assert reloaded["installation_id"] == state["installation_id"]
    assert reloaded["pending_versions"]["0.2.3"] == event_id
    assert "0.2.3" not in reloaded["sent_versions"]


def test_ci_detection_handles_boolean_and_presence_markers():
    assert telemetry._is_ci({"GITHUB_ACTIONS": "true"}) is True
    # Jenkins/TeamCity expose a URL or version, never a boolean.
    assert telemetry._is_ci({"JENKINS_URL": "https://ci.example.test/"}) is True
    assert telemetry._is_ci({"TEAMCITY_VERSION": "2024.12"}) is True
    assert telemetry._is_ci({"CI": "false"}) is False
    assert telemetry._is_ci({"JENKINS_URL": "   "}) is False
    assert telemetry._is_ci({}) is False


class FakeStream:
    def __init__(self, tty):
        self.tty = tty

    def isatty(self):
        return self.tty


class BrokenStream:
    def isatty(self):
        raise ValueError("closed")


def test_interactive_terminal_requires_stdin_and_an_output_tty():
    tty, pipe = FakeStream(True), FakeStream(False)
    assert telemetry._is_interactive_terminal((tty, tty, pipe)) is True
    assert telemetry._is_interactive_terminal((tty, pipe, tty)) is True
    assert telemetry._is_interactive_terminal((pipe, tty, tty)) is False
    assert telemetry._is_interactive_terminal((tty, pipe, pipe)) is False
    assert telemetry._is_interactive_terminal((BrokenStream(), tty, tty)) is False


def test_container_detection_uses_markers_and_never_reports_windows():
    assert telemetry._is_container({"KUBERNETES_SERVICE_HOST": "10.0.0.1"}, "posix") is True
    assert telemetry._is_container({"container": "podman"}, "posix") is True
    assert telemetry._is_container({"KUBERNETES_SERVICE_HOST": "10.0.0.1"}, "nt") is False
    assert telemetry._is_container({}, "nt") is False


def test_activation_payload_keeps_new_signals_boolean():
    event = telemetry.build_event(
        "0.2.3",
        "9c148b7f-93fb-45d2-ae22-34e017d27e39",
        "98412369-135d-4dce-9440-605139e5296e",
        environ={"JENKINS_URL": "https://ci.example.test/"},
        signals={"interactive": 0, "container": 1},
    )
    assert event["schema_version"] == 2
    assert event["ci"] is True
    assert event["container"] is True
    assert event["interactive"] is False
    computed = telemetry.build_event("0.2.3", event["installation_id"], event["event_id"], environ={})
    assert isinstance(computed["interactive"], bool)
    assert isinstance(computed["container"], bool)
    assert "https://ci.example.test/" not in json.dumps(event)
