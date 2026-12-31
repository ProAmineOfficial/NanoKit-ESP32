# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Keeps in touch with the robot and turns three of its reports into private notices for the owner.

Every few seconds the gateway tells the robot that it is there (the cue `alive`) and reads what the robot reports
about itself. When a report changes to one of these, one notice is written for the signed-in owner:

  lasting vibration of the base (not while the robot itself moved or spoke)   "cause unknown, please check"
  air near the robot warm for a minute                                         "this is not a fire detector"
  someone in front of the robot while the shop is closed                       "please check"

A notice says what the robot measured. It never names a cause, a person or an emergency, and nothing is announced
to the public. When the person in front of the robot leaves, the short memory of the conversation is dropped.
"""
from __future__ import annotations

import threading

from .catalog import Catalog
from .dialogue import Dialogue, Resources
from .robot_link import RobotLink

PERIOD_SECONDS = 3.0


class RobotWatch:
    def __init__(self, catalog: Catalog, resources: Resources, dialogue: Dialogue, robot: RobotLink, language: str = "ar"):
        self._catalog, self._dialogue, self._robot = catalog, dialogue, robot
        self._texts = {
            "lasting-vibration": resources.reviewed["owner_notice"]["lasting-vibration"][language],
            "warm": resources.pending["owner_notice"]["warm"][language],
            "after-hours-motion": resources.pending["owner_notice"]["after-hours-motion"][language],
        }
        self._active = {kind: False for kind in self._texts}
        self._present = False

    def observe(self, state: dict | None) -> list[dict]:
        """One report of the robot. Returns the notices it caused: at most one per kind while the condition lasts."""
        if not isinstance(state, dict) or state.get("source") != "device":
            return []
        imu, climate, shop, seen = (state.get(key) if isinstance(state.get(key), dict) else {} for key in ("imu", "climate", "store", "range"))
        now = {
            "lasting-vibration": imu.get("class") == "shaking" and not imu.get("selfInduced"),
            "warm": climate.get("status") == "warm",
            "after-hours-motion": bool(shop.get("afterHours")) and bool(seen.get("present")),
        }
        made = []
        for kind, on in now.items():
            if on and not self._active[kind]:
                made.append(self._catalog.add_notice(kind, self._texts[kind]))
            self._active[kind] = bool(on)
        present = bool(seen.get("present"))
        if self._present and not present:
            self._dialogue.forget()                      # the customer left: nothing of the conversation stays
        self._present = present
        return made

    def run(self, stop: threading.Event, period: float = PERIOD_SECONDS) -> None:
        while not stop.wait(period):
            self._robot.cue("alive")
            self.observe(self._robot.state())
