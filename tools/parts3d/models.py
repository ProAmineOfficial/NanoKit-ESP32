# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The part models of Circuit Studio, one function per shape.

Each function returns a `kit.Model` built from boxes and cylinders. They are original drawings for this
repository: the proportions follow what such a module commonly looks like, they are not measured on a
particular product and not taken from a manufacturer's file. registry/parts.yaml names the function a part
uses (`model:`) and states for every part how true it is meant to be (`fidelity:`).

Sizes are millimetres. The front of a part is at negative Y, so the still picture (seen from the front left,
above) shows what a person sees when the part lies on the bench with its pins away from them.
"""

from __future__ import annotations

import math

from kit import Model

PITCH = 2.54


# ----------------------------------------------------------------------------------------------- helpers

def _board(part: str, w: float, d: float, color: str = "pcb_purple", pins: int = 4, holes: bool = True) -> tuple[Model, float]:
    """A small breakout board with its pin header along the back edge. Returns the model and the top of the board."""
    m = Model(part)
    t = m.pcb(w, d, color, holes=holes and w >= 14, inset=2.3, hole_r=1.1)
    if pins:
        m.header(pins, 0, d / 2 - 1.7, t)
    return m, t


def _passives(m: Model, t: float, spots: list[tuple[float, float, float]], mat: str = "beige") -> None:
    for x, y, rz in spots:
        m.smd(x, y, t, mat=mat, rz=rz)


# ------------------------------------------------------------------------------------------------ modules

def relay_module_4ch(part: str) -> Model:
    m = Model(part)
    t = m.pcb(76, 56, "pcb_blue", inset=3.2)
    for i in range(4):
        x = -27.75 + i * 18.5
        m.box(17.6, 15.2, 15.3, x, 4.5, t, "relay_blue")                    # the relay
        m.box(12.5, 7.5, 0.08, x, 4.5, t + 15.3, "silk")                    # its printed label, as a plain patch
        m.screw_terminal(3, x, 21.5, t, pitch=5.0)                          # NO / COM / NC of this channel
        m.chip(4.6, 6.4, 3.2, x - 3.5, -11.5, t, legs=2)                    # optocoupler
        m.box(4.2, 4.6, 1.5, x + 4.2, -11.0, t, "black")                    # driver transistor
        m.smd(x - 3.5, -17.2, t, rz=0)
        m.node(f"led_ch{i + 1}")
        m.led(x + 4.2, -17.2, t, "led_red", node=f"led_ch{i + 1}")
        m.animate(f"led_ch{i + 1}", "blink", period=3.2, phase=i * 0.25, duty=0.25)
    m.header(6, -16.0, -24.6, t)                                             # GND IN1 IN2 IN3 IN4 VCC
    m.header(3, 24.0, -24.6, t)                                              # supply jumper
    m.box(2.6, 5.2, 6.0, 26.5, -24.6, t + 2.5, "yellow")                    # the jumper cap
    return m


def hc_sr04(part: str) -> Model:
    m = Model(part)
    m.box(45.0, 1.6, 20.0, 0, 0, 0, "pcb_blue")                              # the board stands upright
    for sx in (-1, 1):
        x = sx * 13.0
        m.cyl(8.0, 12.0, x, -13.6, 10.0, "tin", axis="y", seg=28)           # transducer can
        m.cyl(6.6, 0.4, x, -14.0, 10.0, "dark", axis="y", seg=28)           # its mesh
        m.cyl(8.6, 1.4, x, -3.0, 10.0, "black", axis="y", seg=28)
    m.box(10.0, 3.6, 4.0, 0, -2.6, 14.5, "tin")                             # crystal
    m.chip(9.0, 1.2, 4.0, 0, 1.4, 4.0)
    for i in range(4):                                                       # right-angle header at the bottom
        x = (i - 1.5) * PITCH
        m.box(0.64, 0.64, 8.5, x, 2.4, -6.0, "gold")
    m.box(4 * PITCH, 2.5, 2.5, 0, 2.4, 0.2, "black")
    for i in range(3):                                                       # sound, drawn only while animating
        m.node(f"fx_wave{i + 1}", (0, -18.0 - i * 7.0, 10.0))
        m.cyl(11.0 + i * 5.0, 0.25, 0, -18.0 - i * 7.0, 10.0, "wave", node=f"fx_wave{i + 1}", axis="y", seg=32)
        m.animate(f"fx_wave{i + 1}", "pulse", period=1.8, phase=i / 3, scale=1.5)
    return m


def micro_servo(part: str) -> Model:
    m = Model(part)
    m.box(22.6, 12.0, 22.5, 0, 0, 0, "blue")                                # case
    m.box(32.2, 12.0, 2.4, 0, 0, 15.8, "blue")                              # mounting tabs
    for sx in (-1, 1):
        m.cyl(1.1, 2.6, sx * 13.8, 0, 15.7, "black", seg=12)
    m.cyl(5.9, 4.2, -5.4, 0, 22.5, "blue", seg=24)                          # gear housing
    m.cyl(2.8, 4.2, 1.6, 0, 22.5, "blue", seg=16)
    m.cyl(2.3, 3.2, -5.4, 0, 26.7, "white", seg=16)                         # output shaft
    horn = m.node("horn", (-5.4, 0, 29.9))
    m.cyl(3.4, 1.8, -5.4, 0, 29.9, "white", node=horn, seg=18)
    m.box(17.0, 4.6, 1.5, 3.0, 0, 30.0, "white", node=horn)                 # one-armed horn
    m.cyl(2.3, 1.5, 11.5, 0, 30.0, "white", node=horn, seg=14)
    m.animate(horn, "rotate", axis=(0, 0, 1), start=-65, end=65, period=3.0)
    for k, mat in enumerate(("brown", "red", "orange")):                    # signal lead
        y = (k - 1) * 1.3
        m.wire([(11.3, y, 2.0), (24.0, y, 2.0)], mat, r=0.6)
    return m


def potentiometer(part: str) -> Model:
    m = Model(part)
    m.cyl(8.3, 6.5, 0, 0, 3.0, "blue", seg=28)
    m.box(14.0, 4.0, 3.0, 0, -6.5, 0, "dark")
    for i in range(3):
        m.box(1.2, 0.5, 9.0, (i - 1) * 5.0, -7.5, -6.0, "tin")
    m.cyl(3.6, 5.0, 0, 0, 9.5, "tin", seg=18)                               # threaded bush
    knob = m.node("knob", (0, 0, 14.5))
    m.cyl(3.0, 10.0, 0, 0, 14.5, "tin", node=knob, seg=16)                  # shaft
    m.box(0.9, 5.8, 0.3, 0, -0.2, 24.5, "dark", node=knob)                  # the slot that shows its position
    m.animate(knob, "rotate", axis=(0, 0, 1), start=-135, end=135, period=4.0)
    return m


def push_button(part: str) -> Model:
    m = Model(part)
    m.box(6.0, 6.0, 3.4, 0, 0, 0.8, "black")
    m.box(5.6, 5.6, 0.25, 0, 0, 4.2, "tin")
    cap = m.node("cap", (0, 0, 4.4))
    m.cyl(1.75, 1.7, 0, 0, 4.4, "dark", node=cap, seg=18)
    m.animate(cap, "slide", axis=(0, 0, -1), distance=0.7, period=1.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box(0.7, 0.3, 3.4, sx * 3.25, sy * 2.25, -2.6, "tin")
            m.box(0.9, 0.3, 0.9, sx * 3.0, sy * 2.25, 0.0, "tin")
    return m


def led_5mm(part: str, mat: str = "led_red", legs: int = 2) -> Model:
    m = Model(part)
    glow = m.node("glow", (0, 0, 0))
    m.cyl(2.9, 1.0, 0, 0, 0, mat, node=glow, seg=22)                        # flange
    m.cyl(2.5, 5.6, 0, 0, 1.0, mat, node=glow, seg=22)
    m.cyl(2.5, 1.6, 0, 0, 6.6, mat, node=glow, seg=22, r_top=1.5)           # dome, in two steps
    m.cyl(1.5, 0.7, 0, 0, 8.2, mat, node=glow, seg=22, r_top=0.6)
    m.animate(glow, "blink", period=1.4, duty=0.55)
    for i in range(legs):
        x = (i - (legs - 1) / 2) * PITCH
        m.box(0.5, 0.5, 17.0 + (1.6 if i == 0 else 0), x, 0, -17.0 - (1.6 if i == 0 else 0), "tin")   # the longer leg is the anode
    return m


def rgb_led(part: str) -> Model:
    return led_5mm(part, "led_white", legs=4)


def resistor(part: str, bands: tuple[str, ...] = ("red", "red", "brown", "gold")) -> Model:
    m = Model(part)
    m.cyl(1.25, 6.4, -3.2, 0, 1.25, "beige", axis="x", seg=14)
    for k, band in enumerate(bands):
        m.cyl(1.32, 0.55, -2.3 + k * 1.25 + (0.5 if k == len(bands) - 1 else 0), 0, 1.25, band, axis="x", seg=14)
    m.cyl(0.3, 26.0, -13.0, 0, 1.25, "tin", axis="x", seg=8)                # the two leads, as one wire through the body
    return m


def voltage_divider(part: str) -> Model:
    """Two resistors in series; the signal is taken from where they meet."""
    m = Model(part)
    for k, (x, bands) in enumerate(((-9.0, ("brown", "black", "red", "gold")), (9.0, ("red", "black", "red", "gold")))):
        m.cyl(1.25, 6.4, x - 3.2, 0, 1.25, "beige", axis="x", seg=14)
        for b, band in enumerate(bands):
            m.cyl(1.32, 0.55, x - 2.3 + b * 1.25 + (0.5 if b == 3 else 0), 0, 1.25, band, axis="x", seg=14)
    m.cyl(0.3, 44.0, -22.0, 0, 1.25, "tin", axis="x", seg=8)
    m.box(1.4, 1.4, 1.4, 0, 0, 0.55, "tin")                                 # the junction
    m.wire([(0, 0, 1.25), (0, -9.0, 1.25)], "yellow", r=0.5)                # tap to the GPIO
    return m


def touch_pad_coin(part: str) -> Model:
    m = Model(part)
    m.cyl(11.5, 1.9, 0, 0, 0, "copper", seg=40)
    m.cyl(10.4, 0.12, 0, 0, 1.9, "gold", seg=40)
    m.cyl(1.6, 0.5, 7.0, 0, 1.9, "tin", seg=12)                             # solder joint
    m.wire([(7.0, 0, 2.2), (26.0, 0, 2.2)], "yellow", r=0.6)
    return m


def touch_pad_foil(part: str) -> Model:
    m = Model(part)
    m.box(30.0, 30.0, 0.25, 0, 0, 0, "tin")
    m.box(9.0, 6.0, 0.2, 11.0, 0, 0.25, "beige")                            # tape over the stripped wire end
    m.wire([(9.0, 0, 0.7), (32.0, 0, 0.7)], "yellow", r=0.6)
    return m


def uln2003_board(part: str) -> Model:
    m = Model(part)
    t = m.pcb(35, 32, "pcb_green", inset=2.6, hole_r=1.3)
    m.chip(19.5, 6.4, 3.4, -2.0, 2.0, t, legs=8)
    m.box(14.0, 5.8, 7.0, -2.0, 11.6, t, "white")                           # motor socket
    m.header(4, -9.0, -12.5, t)
    m.header(2, 11.5, -12.5, t)
    for i in range(4):
        m.node(f"led{i + 1}")
        m.led(-9.0 + i * 3.2, -6.0, t, "led_red", node=f"led{i + 1}")
        m.animate(f"led{i + 1}", "blink", period=1.2, phase=i * 0.25, duty=0.3)
    _passives(m, t, [(9.0, -5.0, 90), (12.5, -5.0, 90)])
    return m


def stepper_28byj48(part: str) -> Model:
    m = Model(part)
    m.cyl(14.0, 19.0, 0, 0, 0, "tin", seg=36)
    m.box(42.0, 7.0, 1.0, 0, 0, 18.0, "tin")                                # mounting ears
    for sx in (-1, 1):
        m.cyl(3.5, 1.0, sx * 17.5, 0, 18.0, "tin", seg=16)
        m.cyl(2.1, 1.1, sx * 17.5, 0, 18.0, "black", seg=14)
    m.box(14.6, 6.0, 17.0, 0, -15.0, 0.5, "blue")                           # cable cover
    m.cyl(4.6, 1.5, 0, 8.0, 19.0, "tin", seg=20)                            # the shaft sits off centre
    shaft = m.node("shaft", (0, 8.0, 20.5))
    m.cyl(2.5, 9.0, 0, 8.0, 20.5, "gold", node=shaft, seg=16)
    m.box(5.4, 3.0, 6.0, 0, 8.0, 23.6, "gold", node=shaft)                  # the flats of the shaft
    m.animate(shaft, "spin", axis=(0, 0, 1), period=4.0)
    for k, mat in enumerate(("blue", "light_blue", "yellow", "orange", "red")):
        m.wire([((k - 2) * 1.6, -18.0, 4.0), ((k - 2) * 1.6, -30.0, 4.0)], mat, r=0.6)
    return m


def reflectance_array(part: str) -> Model:
    m = Model(part)
    t = m.pcb(70, 16, "pcb_black", holes=False)
    for i in range(5):
        x = (i - 2) * 13.0
        m.box(5.8, 4.4, 2.6, x, -3.0, t, "black")                           # emitter and detector in one housing
        m.cyl(1.0, 0.25, x - 1.3, -3.0, t + 2.6, "light_blue", seg=10)
        m.cyl(1.0, 0.25, x + 1.3, -3.0, t + 2.6, "dark", seg=10)
        m.smd(x, 2.2, t, rz=0)
    m.header(7, 0, 6.3, t)
    for sx in (-1, 1):
        m.cyl(1.6, 0.08, sx * 32.0, -5.0, t, "gold", seg=14)
        m.cyl(1.1, 0.1, sx * 32.0, -5.0, t, "black", seg=14)
    return m


def tb6612fng(part: str) -> Model:
    m = Model(part)
    t = m.pcb(20.6, 20.6, "pcb_red", holes=False)
    m.chip(8.2, 5.4, 1.5, 0, 0, t, legs=12)
    m.header(8, -8.9, 0, t, axis="y")
    m.header(8, 8.9, 0, t, axis="y")
    _passives(m, t, [(-2.5, 6.0, 0), (2.5, 6.0, 0), (0, -6.0, 0)])
    return m


def buck_regulator(part: str) -> Model:
    m = Model(part)
    t = m.pcb(43, 21, "pcb_blue", inset=2.4, hole_r=1.2)
    m.box(12.2, 12.2, 6.8, 9.0, 0, t, "dark")                               # inductor
    m.box(8.0, 8.0, 0.1, 9.0, 0, t + 6.8, "grey")
    m.electrolytic(4.0, 10.5, -14.5, -4.0, t)
    m.electrolytic(4.0, 10.5, -14.5, 5.0, t)
    m.chip(9.8, 8.6, 4.2, -3.6, -3.4, t)                                    # regulator
    m.box(9.5, 4.8, 9.6, -3.4, 6.2, t, "blue")                              # trimmer
    m.cyl(1.2, 1.5, -7.0, 6.2, t + 9.6, "gold", seg=10)
    for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        m.box(3.4, 3.4, 0.1, sx * 19.3, sy * 8.3, t, "gold")                # IN+ IN- OUT+ OUT- pads
    return m


def bec_5v(part: str) -> Model:
    m = Model(part)
    m.box(32.0, 16.0, 8.0, 0, 0, 0, "black")                                # the module inside heat-shrink
    m.box(22.0, 10.0, 0.1, 0, 0, 8.0, "yellow")                             # its label
    m.wire([(-16.0, -2.5, 4.0), (-34.0, -2.5, 4.0)], "red", r=0.9)
    m.wire([(-16.0, 2.5, 4.0), (-34.0, 2.5, 4.0)], "black", r=0.9)
    for k, mat in enumerate(("brown", "red", "orange")):
        m.wire([(16.0, (k - 1) * 1.4, 4.0), (32.0, (k - 1) * 1.4, 4.0)], mat, r=0.6)
    m.box(7.8, 2.6, 14.0, 39.0, 0, -3.0, "black", rz=0)                     # the servo-style plug
    return m


def esp32_cam(part: str) -> Model:
    m = Model(part)
    t = m.pcb(40.5, 27.0, "pcb_black", holes=False)
    m.box(16.0, 18.0, 3.1, 10.0, 0, t, "tin")                               # module shield
    m.box(8.4, 8.4, 4.6, -7.0, 0, t + 1.2, "black")                         # camera
    m.cyl(3.4, 2.2, -7.0, 0, t + 5.8, "dark", seg=20)
    m.cyl(2.0, 0.3, -7.0, 0, t + 8.0, "glass", seg=16)
    m.box(9.0, 12.0, 0.25, -7.0, 0, t, "orange")                            # flex
    m.box(2.8, 2.8, 1.2, -17.0, 9.5, t, "led_white")                        # flash LED
    m.header(8, 0, -12.2, t, up=0.0, down=8.5)
    m.header(8, 0, 12.2, t, up=0.0, down=8.5)
    return m


def ov2640_camera(part: str) -> Model:
    m = Model(part)
    m.box(8.5, 8.5, 5.0, 0, 0, 0, "black")
    m.cyl(3.6, 2.6, 0, 0, 5.0, "dark", seg=22)
    m.cyl(2.1, 0.3, 0, 0, 7.6, "glass", seg=18)
    m.box(6.0, 21.0, 0.3, 0, 14.5, 0, "orange")                             # flex cable
    m.box(8.6, 4.0, 0.5, 0, 25.0, 0, "gold")                                # its contacts
    return m


def wheel_encoder(part: str) -> Model:
    m = Model(part)
    disc = m.node("disc", (0, 0, 14.0))
    m.cyl(1.6, 3.0, 0, -1.5, 14.0, "dark", node=disc, axis="y", seg=14)     # hub on the motor shaft
    m.cyl(12.0, 0.3, 0, -0.15, 14.0, "grey", node=disc, axis="y", seg=32)   # the wheel
    for k in range(16):                                                     # its slots, drawn as dark marks near the rim
        a = math.radians(k * 22.5)
        m.cyl(1.05, 0.5, math.sin(a) * 9.0, -0.25, 14.0 + math.cos(a) * 9.0, "dark", node=disc, axis="y", seg=6)
    m.animate(disc, "spin", axis=(0, 1, 0), period=2.4)
    m.box(14.0, 16.0, 1.6, 0, 0, 0, "pcb_blue")
    m.box(12.0, 4.0, 9.0, 0, -4.2, 1.6, "black")                            # the fork: light on one side
    m.box(12.0, 4.0, 9.0, 0, 4.2, 1.6, "black")                             # detector on the other
    m.header(3, 0, 0, 1.6, axis="x", up=0.0, down=7.0)
    return m


def stepper_driver(part: str) -> Model:
    m = Model(part)
    t = m.pcb(20.3, 15.3, "pcb_red", holes=False)
    m.chip(5.2, 5.2, 1.1, 0, 0.6, t)
    for k in range(5):                                                      # heat sink
        m.box(8.6, 0.9, 5.0, 0, 0.6 + (k - 2) * 1.9, t + 1.1, "steel")
    m.box(8.6, 8.6, 1.0, 0, 0.6, t + 1.1, "steel")
    m.cyl(1.5, 1.6, 6.4, -4.6, t, "tin", seg=12)                            # current trimmer
    m.header(8, 0, -6.3, t, up=0.0, down=8.5)
    m.header(8, 0, 6.3, t, up=0.0, down=8.5)
    return m


def limit_switch(part: str) -> Model:
    m = Model(part)
    m.box(20.0, 6.4, 10.2, 0, 0, 0, "black")
    for x in (-8.0, 0.0, 8.0):
        m.box(3.0, 0.5, 6.0, x, 0, -6.0, "tin")
    m.cyl(1.0, 6.5, -5.2, -3.25, 2.6, "tin", axis="y", seg=10)              # mounting holes
    m.cyl(1.0, 6.5, 5.2, -3.25, 7.6, "tin", axis="y", seg=10)
    lever = m.node("lever", (-9.0, 0, 10.6))
    m.box(19.0, 4.2, 0.4, 0.5, 0, 11.4, "steel", node=lever)
    m.cyl(2.4, 4.0, 9.5, -2.0, 12.6, "steel", node=lever, axis="y", seg=14)  # roller
    m.animate(lever, "rotate", axis=(0, 1, 0), start=0, end=7, period=1.8)
    m.box(2.0, 2.0, 1.2, -2.0, 0, 10.2, "red")                              # the plunger under the lever
    return m


def slide_switch(part: str) -> Model:
    m = Model(part)
    m.box(8.6, 3.6, 3.5, 0, 0, 0, "steel")                                   # the metal case
    m.box(5.2, 1.6, 0.3, 0, 0, 3.5, "black")                                 # the slot the knob moves in
    knob = m.node("knob", (-1.0, 0, 3.5))
    m.box(2.0, 1.5, 2.4, 0, 0, 3.5, "black", node=knob)
    m.animate(knob, "slide", axis=(1, 0, 0), distance=2.0, period=2.2)
    for x in (-2.5, 0.0, 2.5):
        m.box(0.6, 0.3, 3.6, x, 0, -3.6, "tin")
    return m


def emergency_stop(part: str) -> Model:
    m = Model(part)
    m.box(68.0, 68.0, 44.0, 0, 0, 0, "yellow")
    m.cyl(20.0, 3.0, 0, 0, 44.0, "black", seg=36)
    head = m.node("head", (0, 0, 47.0))
    m.cyl(11.0, 9.0, 0, 0, 47.0, "red", node=head, seg=28)
    m.cyl(19.5, 9.0, 0, 0, 56.0, "red", node=head, seg=36, r_top=17.0)
    m.cyl(17.0, 2.0, 0, 0, 65.0, "red", node=head, seg=36, r_top=10.0)
    m.animate(head, "slide", axis=(0, 0, -1), distance=5.0, period=2.4)
    m.cyl(5.0, 6.0, 20.0, -34.0, 12.0, "grey", axis="y", seg=16)            # cable gland (drawn into the front)
    return m


def soil_moisture(part: str) -> Model:
    m = Model(part)
    m.box(22.5, 78.0, 1.6, 0, -9.0, 0, "pcb_black")
    m.prism([(-11.25, -48.0), (0.0, -62.0), (11.25, -48.0)], 1.6, 0, "pcb_black")      # the pointed tip
    m.box(18.0, 0.4, 0.06, 0, 6.0, 1.6, "silk")                             # the line the soil must stay below
    m.box(8.0, 5.2, 6.0, 0, 26.5, 1.6, "white")                             # connector
    m.chip(4.9, 3.9, 1.5, -4.0, 17.0, 1.6, legs=4)
    _passives(m, 1.6, [(4.0, 18.0, 0), (4.0, 14.5, 0), (-4.5, 11.5, 0)])
    return m


def float_switch(part: str) -> Model:
    m = Model(part)
    m.cyl(4.0, 48.0, 0, 0, 0, "white", seg=18)
    m.cyl(7.5, 2.0, 0, 0, 0, "white", seg=22)                               # end stop
    m.cyl(8.0, 5.0, 0, 0, 43.0, "white", seg=6)                             # nut
    m.cyl(5.0, 9.0, 0, 0, 48.0, "white", seg=18)                            # thread
    body = m.node("float", (0, 0, 6.0))
    m.cyl(11.5, 15.0, 0, 0, 6.0, "black", node=body, seg=28)
    m.animate(body, "slide", axis=(0, 0, 1), distance=18.0, period=3.2)
    m.wire([(-1.2, 0, 57.0), (-1.2, 0, 76.0)], "black", r=0.8)
    m.wire([(1.2, 0, 57.0), (1.2, 0, 76.0)], "black", r=0.8)
    return m


def mosfet_module(part: str) -> Model:
    m = Model(part)
    t = m.pcb(34, 17, "pcb_red", inset=2.2, hole_r=1.0)
    m.box(6.6, 6.2, 2.4, 0, 0.5, t, "black")                                # the transistor
    m.box(5.4, 4.0, 0.5, 0, 5.2, t, "tin")
    m.screw_terminal(2, -11.5, 2.5, t, axis="y", mat="green")
    m.screw_terminal(2, 11.5, 2.5, t, axis="y", mat="green")
    m.header(3, 0, -6.6, t)
    m.node("led")
    m.led(6.2, -2.4, t, "led_red", node="led")
    m.animate("led", "blink", period=2.0, duty=0.5)
    return m


def ntc_probe(part: str) -> Model:
    m = Model(part)
    m.cyl(2.5, 25.0, -45.0, 0, 2.5, "steel", axis="x", seg=16)              # the sealed tip
    m.cyl(2.0, 46.0, -20.0, 0, 2.5, "black", axis="x", seg=12)              # cable
    m.wire([(26.0, -0.9, 2.5), (40.0, -0.9, 2.5)], "red", r=0.6)
    m.wire([(26.0, 0.9, 2.5), (40.0, 0.9, 2.5)], "black", r=0.6)
    return m


def ir_break_beam(part: str) -> Model:
    m = Model(part)
    for sx in (-1, 1):
        x = sx * 22.0
        m.box(8.0, 12.0, 20.0, x, 0, 0, "black")
        # The emitter (left) and the receiver (right) look at each other through a small window.
        m.cyl(2.5, 1.2, x + (4.0 if sx < 0 else -5.2), 0, 13.0, "led_red" if sx < 0 else "glass", axis="x", seg=14)
        m.wire([(x, 0, 0.6), (x, 14.0, 0.6)], "black", r=0.9)
    beam = m.node("fx_beam", (0, 0, 13.0))
    m.cyl(0.5, 35.0, -17.5, 0, 13.0, "led_red", node=beam, axis="x", seg=8)
    m.animate(beam, "blink", period=1.6, duty=0.7)
    return m


def esc_4in1(part: str) -> Model:
    m = Model(part)
    t = m.pcb(41, 41, "pcb_black", inset=3.0, hole_r=1.6)
    for sy in (-1, 1):
        for k in range(6):
            m.box(3.6, 4.2, 0.4, (k - 2.5) * 5.4, sy * 17.4, t, "gold")     # motor pads, three per motor
    for ix in range(4):
        for iy in range(3):
            m.box(4.6, 5.6, 0.9, (ix - 1.5) * 6.4, (iy - 1) * 7.6, t, "black")   # power transistors
    m.box(11.0, 3.2, 3.0, 0, -11.0, t, "white")                             # signal connector
    m.cyl(5.0, 20.0, -27.0, 0, 5.0, "dark", axis="x", seg=18)               # the capacitor on the battery leads
    m.wire([(-20.0, -3.0, 2.2), (-36.0, -3.0, 2.2)], "red", r=1.5)
    m.wire([(-20.0, 3.0, 2.2), (-36.0, 3.0, 2.2)], "black", r=1.5)
    return m


def lipo_battery(part: str) -> Model:
    m = Model(part)
    m.box(74.0, 34.0, 20.0, 0, 0, 0, "dark")
    m.box(52.0, 34.2, 0.1, -4.0, 0, 20.0, "yellow")                         # label
    m.box(40.0, 0.1, 12.0, -4.0, -17.1, 4.0, "yellow")
    m.wire([(37.0, -5.0, 12.0), (52.0, -5.0, 12.0)], "red", r=1.6)
    m.wire([(37.0, 5.0, 12.0), (52.0, 5.0, 12.0)], "black", r=1.6)
    m.box(16.0, 16.0, 8.0, 60.0, 0, 8.0, "yellow")                          # main plug
    for k, mat in enumerate(("black", "blue", "yellow", "red")):
        m.wire([(37.0, (k - 1.5) * 1.3, 3.0), (48.0, (k - 1.5) * 1.3, 3.0)], mat, r=0.5)
    m.box(4.5, 9.0, 5.0, 50.5, 0, 0.5, "white")                             # balance plug
    return m


def power_distribution_board(part: str) -> Model:
    m = Model(part)
    t = m.pcb(36, 36, "pcb_black", inset=2.8, hole_r=1.6)
    for sx, sy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        m.box(7.0 if sx else 9.0, 9.0 if sx else 7.0, 0.3, sx * 12.5, sy * 12.5, t, "gold")
    m.box(9.0, 5.0, 0.3, -3.0, 0, t, "gold")
    m.box(9.0, 5.0, 0.3, 6.0, 0, t, "tin")
    return m


def buzzer(part: str) -> Model:
    m = Model(part)
    m.cyl(6.0, 9.5, 0, 0, 0, "black", seg=28)
    m.cyl(1.1, 0.2, 0, 0, 9.5, "dark", seg=12)
    m.box(4.0, 0.3, 0.1, 3.2, 0, 9.5, "silk")                               # the plus mark
    m.box(0.3, 4.0, 0.1, 3.2, 0, 9.5, "silk")
    for sx in (-1, 1):
        m.box(0.6, 0.6, 7.0, sx * 3.8, 0, -7.0, "tin")
    for i in range(3):
        m.node(f"fx_wave{i + 1}", (0, 0, 12.0 + i * 4.0))
        m.cyl(7.0 + i * 3.5, 0.2, 0, 0, 12.0 + i * 4.0, "wave", node=f"fx_wave{i + 1}", seg=28)
        m.animate(f"fx_wave{i + 1}", "pulse", period=1.2, phase=i / 3, scale=1.4)
    return m


def dht22(part: str) -> Model:
    m = Model(part)
    m.box(15.1, 7.7, 20.0, 0, 0, 0, "white")
    m.box(15.1, 3.0, 5.2, 0, 2.35, 20.0, "white")                           # mounting tab
    m.cyl(1.5, 3.2, 0, 0.7, 22.6, "dark", axis="y", seg=12)
    for k in range(6):                                                      # the grille
        m.box(11.0, 0.2, 1.1, 0, -3.9, 3.2 + k * 2.6, "grey")
    for i in range(4):
        m.box(0.6, 0.4, 7.0, (i - 1.5) * PITCH, 0, -7.0, "tin")
    return m


def speaker(part: str) -> Model:
    m = Model(part)
    m.cyl(14.0, 1.0, 0, 0, 5.0, "tin", seg=36)                              # rim
    m.cyl(13.0, 4.2, 0, 0, 1.0, "dark", seg=36, r_top=13.0)
    m.cyl(12.2, 0.6, 0, 0, 5.6, "black", seg=36, r_top=5.0)                 # cone, seen from the front
    m.cyl(4.6, 0.9, 0, 0, 5.9, "dark", seg=20, r_top=3.0)                   # dust cap
    m.cyl(7.5, 4.0, 0, 0, -3.0, "tin", seg=24)                              # magnet
    for sy in (-1, 1):
        m.box(3.0, 1.6, 0.4, 12.0, sy * 3.0, 0.6, "gold")
    for i in range(3):
        m.node(f"fx_wave{i + 1}", (0, 0, 9.0 + i * 5.0))
        m.cyl(9.0 + i * 5.0, 0.2, 0, 0, 9.0 + i * 5.0, "wave", node=f"fx_wave{i + 1}", seg=32)
        m.animate(f"fx_wave{i + 1}", "pulse", period=1.4, phase=i / 3, scale=1.4)
    return m


def oled_display(part: str) -> Model:
    m = Model(part)
    t = m.pcb(27.3, 27.8, "pcb_blue", inset=2.2, hole_r=1.0)
    m.box(26.7, 19.3, 1.5, 0, -1.6, t, "screen")
    m.box(21.7, 10.9, 0.06, 0, -0.2, t + 1.5, "black")
    eyes = m.node("eyes", (0, -0.2, t + 1.56))
    for sx in (-1, 1):                                                      # two eyes on the screen: what the display shows is up to the firmware
        m.box(3.4, 5.2, 0.06, sx * 4.6, -0.2, t + 1.56, "lit", node=eyes)
    m.animate(eyes, "blink", period=3.4, duty=0.92)
    m.header(4, 0, 11.6, t)
    return m


def level_shifter(part: str) -> Model:
    m = Model(part)
    t = m.pcb(15.6, 13.4, "pcb_red", holes=False)
    for i in range(4):
        x = (i - 1.5) * 3.2
        m.box(1.5, 2.9, 1.0, x, 0, t, "black")                              # one transistor per channel
        m.smd(x, 3.2, t, w=1.2, d=0.7, rz=90)
        m.smd(x, -3.2, t, w=1.2, d=0.7, rz=90)
    m.header(6, 0, -5.3, t, up=0.0, down=8.5)                               # low-voltage side
    m.header(6, 0, 5.3, t, up=0.0, down=8.5)                                # high-voltage side
    return m


# ---------------------------------------------------------------------------------- small sensor breakouts

def breakout(part: str, w: float = 15.5, d: float = 13.0, color: str = "pcb_purple", pins: int = 4, feature: str = "chip") -> Model:
    """A small sensor board. `feature` adds what tells the boards apart at a glance."""
    m, t = _board(part, w, d, color, pins)
    front = -d / 2 + 4.2
    if feature == "chip":
        m.chip(3.6, 3.6, 0.9, 0, front, t)
    elif feature == "can":                                                  # pressure or humidity sensor under a metal lid
        m.box(2.6, 2.6, 0.95, 0, front, t, "tin")
        m.cyl(0.3, 0.05, 0.6, front - 0.6, t + 0.95, "black", seg=8)
    elif feature == "white":                                                # humidity sensor with a membrane
        m.box(2.6, 2.6, 0.9, 0, front, t, "black")
        m.box(1.5, 1.5, 0.06, 0, front, t + 0.9, "white")
    elif feature == "imu":
        m.chip(4.1, 4.1, 0.95, 0, front, t)
        m.box(0.3, 4.6, 0.04, -5.0, front, t, "silk")                       # the axes printed on the board
        m.box(4.6, 0.3, 0.04, -3.0, front - 2.2, t, "silk")
    elif feature == "light":
        m.box(3.0, 1.7, 0.8, 0, front, t, "black")
        m.box(1.3, 1.0, 0.06, 0, front, t + 0.8, "glass")
    elif feature == "colour":
        m.box(2.5, 2.1, 1.0, -1.6, front, t, "black")
        m.box(1.4, 1.2, 0.06, -1.6, front, t + 1.0, "glass")
        m.node("lamp")
        m.led(2.6, front, t, "led_white", node="lamp")
        m.animate("lamp", "blink", period=2.6, duty=0.8)
    elif feature == "tof":
        m.box(4.9, 2.6, 1.6, 0, front, t, "black")
        m.box(1.4, 1.4, 0.06, -1.2, front, t + 1.6, "glass")               # emitter window
        m.box(1.4, 1.4, 0.06, 1.2, front, t + 1.6, "glass")                # receiver window
    elif feature == "flow":
        m.box(6.0, 6.0, 2.2, 0, front, t, "black")
        m.cyl(1.6, 0.5, 0, front, t + 2.2, "glass", seg=14)                # lens
    elif feature == "shunt":
        m.chip(3.0, 3.0, 1.1, -3.4, front, t)
        m.smd(3.0, front, t, w=6.4, d=3.2, h=0.7, mat="black")             # current shunt
        m.box(3.4, 1.4, 0.05, 3.0, front, t + 0.7, "silk")
    elif feature == "eeprom":
        m.chip(9.6, 6.4, 3.3, 0, front + 1.2, t, legs=4)
    elif feature == "mux":
        m.chip(7.8, 4.4, 1.2, 0, 0, t, legs=12)
        m.header(8, 0, -d / 2 + 1.7, t)                                    # the eight downstream channels
    elif feature == "generic":
        m.chip(4.0, 4.0, 1.0, 0, front, t)
        m.box(6.0, 0.35, 0.04, 0, front + 3.4, t, "silk")
    _passives(m, t, [(-w / 2 + 3.0, front + 3.6, 0), (w / 2 - 3.0, front + 3.6, 0)])
    return m


def microphone_i2s(part: str) -> Model:
    m = Model(part)
    m.cyl(7.0, 1.2, 0, 0, 0, "pcb_purple", seg=32)
    m.box(4.7, 3.8, 1.0, 0, 0, 1.2, "tin")                                  # microphone can
    m.cyl(0.5, 0.05, 0, 0, 2.2, "black", seg=10)                            # sound port
    for k in range(6):
        a = math.radians(k * 60)
        m.cyl(0.7, 0.06, math.cos(a) * 5.3, math.sin(a) * 5.3, 1.2, "gold", seg=10)
    return m


def amplifier_i2s(part: str) -> Model:
    m, t = _board(part, 19.5, 18.0, "pcb_blue", 7)
    m.chip(3.2, 3.2, 0.9, -2.0, -2.0, t)
    m.screw_terminal(2, 0, -5.4, t, pitch=3.5, mat="green")                 # speaker output
    _passives(m, t, [(5.5, 1.0, 0), (-6.5, 1.0, 0)])
    return m


def gnss_module(part: str) -> Model:
    m = Model(part)
    t = m.pcb(36, 26, "pcb_blue", inset=2.3, hole_r=1.1)
    m.box(25.0, 25.0, 4.0, -4.5, 0, t, "beige")                             # ceramic patch antenna
    m.box(21.0, 21.0, 0.08, -4.5, 0, t + 4.0, "tin")
    m.cyl(0.9, 0.3, -2.5, 2.0, t + 4.08, "tin", seg=10)                     # feed point
    m.box(6.4, 12.6, 2.6, 13.2, 0, t, "tin")                                # receiver under its lid
    m.box(3.0, 7.6, 3.6, 13.2, -9.0, t, "white")
    return m


def microsd_module(part: str) -> Model:
    m = Model(part)
    t = m.pcb(42, 24, "pcb_blue", inset=2.4, hole_r=1.1)
    m.box(14.8, 14.6, 1.9, -11.0, 0, t, "tin")                              # card socket
    m.box(11.0, 14.0, 0.8, -19.0, 0, t + 0.5, "black")                      # the card
    m.chip(5.0, 4.4, 1.5, 4.0, 2.0, t, legs=7)
    m.box(6.5, 3.6, 1.7, 4.0, -5.0, t, "black")                             # regulator
    m.header(6, 17.0, 0, t, axis="y")
    return m


def generic_board(part: str) -> Model:
    return breakout(part, 20.0, 16.0, "pcb_green", 4, "generic")


# --------------------------------------------------------------------------------------------- the list
# model name (registry/parts.yaml `model:`) -> function and its arguments.
MODELS: dict[str, tuple] = {
    "relay_module_4ch": (relay_module_4ch, {}), "hc_sr04": (hc_sr04, {}), "micro_servo": (micro_servo, {}),
    "potentiometer": (potentiometer, {}), "push_button": (push_button, {}), "slide_switch": (slide_switch, {}), "led_5mm_red": (led_5mm, {"mat": "led_red"}),
    "led_5mm_green": (led_5mm, {"mat": "led_green"}), "rgb_led": (rgb_led, {}), "resistor": (resistor, {}),
    "voltage_divider": (voltage_divider, {}), "touch_pad_coin": (touch_pad_coin, {}), "touch_pad_foil": (touch_pad_foil, {}),
    "uln2003_board": (uln2003_board, {}), "stepper_28byj48": (stepper_28byj48, {}), "reflectance_array": (reflectance_array, {}),
    "tb6612fng": (tb6612fng, {}), "buck_regulator": (buck_regulator, {}), "bec_5v": (bec_5v, {}), "esp32_cam": (esp32_cam, {}),
    "ov2640_camera": (ov2640_camera, {}), "wheel_encoder": (wheel_encoder, {}), "stepper_driver": (stepper_driver, {}),
    "limit_switch": (limit_switch, {}), "emergency_stop": (emergency_stop, {}), "soil_moisture": (soil_moisture, {}),
    "float_switch": (float_switch, {}), "mosfet_module": (mosfet_module, {}), "ntc_probe": (ntc_probe, {}),
    "ir_break_beam": (ir_break_beam, {}), "esc_4in1": (esc_4in1, {}), "lipo_battery": (lipo_battery, {}),
    "power_distribution_board": (power_distribution_board, {}), "buzzer": (buzzer, {}), "dht22": (dht22, {}),
    "speaker": (speaker, {}), "oled_display": (oled_display, {}), "level_shifter": (level_shifter, {}),
    "microphone_i2s": (microphone_i2s, {}), "amplifier_i2s": (amplifier_i2s, {}), "gnss_module": (gnss_module, {}),
    "microsd_module": (microsd_module, {}), "generic_board": (generic_board, {}),
    "breakout_sht31": (breakout, {"w": 12.7, "d": 12.7, "color": "pcb_purple", "pins": 4, "feature": "white"}),
    "breakout_bme280": (breakout, {"w": 13.0, "d": 10.5, "color": "pcb_purple", "pins": 4, "feature": "can"}),
    "breakout_dps310": (breakout, {"w": 17.8, "d": 15.3, "color": "pcb_blue", "pins": 6, "feature": "can"}),
    "breakout_mpu6050": (breakout, {"w": 21.0, "d": 16.0, "color": "pcb_blue", "pins": 8, "feature": "imu"}),
    "breakout_icm20948": (breakout, {"w": 25.4, "d": 17.8, "color": "pcb_black", "pins": 9, "feature": "imu"}),
    "breakout_bh1750": (breakout, {"w": 18.5, "d": 13.9, "color": "pcb_blue", "pins": 5, "feature": "light"}),
    "breakout_tcs34725": (breakout, {"w": 20.4, "d": 20.4, "color": "pcb_blue", "pins": 7, "feature": "colour"}),
    "breakout_vl53l1x": (breakout, {"w": 17.8, "d": 12.7, "color": "pcb_black", "pins": 6, "feature": "tof"}),
    "breakout_pmw3901": (breakout, {"w": 25.0, "d": 25.0, "color": "pcb_black", "pins": 7, "feature": "flow"}),
    "breakout_ina219": (breakout, {"w": 25.6, "d": 22.3, "color": "pcb_blue", "pins": 6, "feature": "shunt"}),
    "breakout_ina226": (breakout, {"w": 25.6, "d": 20.4, "color": "pcb_purple", "pins": 8, "feature": "shunt"}),
    "breakout_at24c256": (breakout, {"w": 27.0, "d": 12.0, "color": "pcb_blue", "pins": 4, "feature": "eeprom"}),
    "breakout_tca9548a": (breakout, {"w": 30.6, "d": 17.8, "color": "pcb_blue", "pins": 8, "feature": "mux"}),
}


def build(model: str, part: str) -> Model:
    function, arguments = MODELS[model]
    return function(part, **arguments)
