# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Reports of the robot that become private notices for the owner: once per event, and worded without a cause."""
from __future__ import annotations

import json
import threading

from al_bashir_gateway.robot_link import RobotLink
from al_bashir_gateway.watch import RobotWatch


def report(**changes) -> dict:
    state = {"source": "device", "imu": {"class": "rest", "selfInduced": False}, "climate": {"status": "ok"}, "store": {"afterHours": False}, "range": {"present": False}}
    for key, value in changes.items():
        state[key] = {**state[key], **value}
    return state


def watch_of(catalog, resources, dialogue, robot=None) -> RobotWatch:
    return RobotWatch(catalog, resources, dialogue, robot or RobotLink())


def test_lasting_vibration_is_one_private_notice_with_an_unknown_cause(catalog, resources, dialogue):
    watch = watch_of(catalog, resources, dialogue)
    assert watch.observe(report()) == []
    made = watch.observe(report(imu={"class": "shaking"}))
    assert [n["kind"] for n in made] == ["lasting-vibration"]
    assert made[0]["message"] == "رصدت اهتزازاً مستمراً في قاعدة الروبوت. السبب غير معروف. يرجى التحقق."
    assert watch.observe(report(imu={"class": "shaking"})) == []          # the same shaking is not reported again
    watch.observe(report())
    assert len(watch.observe(report(imu={"class": "shaking"}))) == 1      # a new episode is
    for word in ("زلزال", "إخلاء", "earthquake", "evacuat"):
        assert word not in json.dumps(catalog.alerts(), ensure_ascii=False)


def test_the_robots_own_shaking_and_a_single_knock_are_no_notice(catalog, resources, dialogue):
    watch = watch_of(catalog, resources, dialogue)
    assert watch.observe(report(imu={"class": "shaking", "selfInduced": True})) == []
    assert watch.observe(report(imu={"class": "knock"})) == []
    assert watch.observe(report(imu={"class": "tilt"})) == []
    assert catalog.alerts() == []


def test_warm_air_and_movement_after_closing(catalog, resources, dialogue):
    watch = watch_of(catalog, resources, dialogue)
    warm = watch.observe(report(climate={"status": "warm"}))
    assert [n["kind"] for n in warm] == ["warm"] and "ليس كاشف حريق" in warm[0]["message"]
    assert watch.observe(report(climate={"status": "sensor-fault"})) == []          # a silent sensor is not warm air
    assert watch.observe(report(range={"present": True})) == []                      # a customer during opening hours is no notice
    closed = watch.observe(report(store={"afterHours": True}, range={"present": True}))
    assert [n["kind"] for n in closed] == ["after-hours-motion"]
    for word in ("سارق", "سرقة", "لص", "thief", "theft"):
        assert word not in closed[0]["message"]


def test_a_customer_never_sees_these_notices(catalog, resources, dialogue):
    watch = watch_of(catalog, resources, dialogue)
    notice = watch.observe(report(imu={"class": "shaking"}))[0]["message"]
    for question in ("red car", "what do you have", "hello", "alerts"):
        assert notice not in json.dumps(dialogue.ask(question, "ar"), ensure_ascii=False)


def test_when_the_customer_leaves_the_conversation_is_forgotten(catalog, resources, dialogue):
    watch = watch_of(catalog, resources, dialogue)
    watch.observe(report(range={"present": True}))
    dialogue.ask("red car", "en", session="s")
    assert "1500" in dialogue.ask("how much is it", "en", session="s")["reply"]
    watch.observe(report(range={"present": False}))
    assert "1500" not in dialogue.ask("how much is it", "en", session="s")["reply"]


def test_anything_that_is_not_a_report_of_the_robot_is_ignored(catalog, resources, dialogue):
    watch = watch_of(catalog, resources, dialogue)
    for junk in (None, "text", [], {}, {"source": "gateway", "imu": {"class": "shaking"}}, {"source": "device", "imu": "shaking"}):
        assert watch.observe(junk) == []
    assert catalog.alerts() == []


def test_the_watch_tells_the_robot_that_the_gateway_is_alive(catalog, resources, dialogue):
    sent = []

    class Answer:
        status = 200
        def read(self, *_): return json.dumps(report(imu={"class": "shaking"})).encode()
        def __enter__(self): return self
        def __exit__(self, *_): return False

    def robot(request, timeout=None):
        sent.append((request.full_url, request.data))
        return Answer()
    stop = threading.Event()
    watch = watch_of(catalog, resources, dialogue, RobotLink("http://robot", "token", opener=robot))
    thread = threading.Thread(target=watch.run, args=(stop, 0.02), daemon=True)
    thread.start()
    for _ in range(200):
        if catalog.alerts():
            break
        stop.wait(0.02)
    stop.set(); thread.join(timeout=2)
    assert ("http://robot/api/cue", b"cue=alive") in sent and [a["kind"] for a in catalog.alerts()] == ["lasting-vibration"]
