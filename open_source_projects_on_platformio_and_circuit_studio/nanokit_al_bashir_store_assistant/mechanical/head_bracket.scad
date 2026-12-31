// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir - head bracket for an SG90-class micro servo. OpenSCAD source, parametric.
//
// One printed part carries the face display, the ultrasonic sensor and the status LED and sits on the servo horn,
// so the three always turn together. The servo itself is held in the base (base_servo_mount, second module).
//
// STATUS: PROPOSED. Every dimension below is a starting value taken from the usual drawings of such parts. None
// was measured on the owner's parts, the part was never printed, and this file was not even rendered when it was
// written (no OpenSCAD on the machine that wrote it). Measure your own servo, display and sensor with a calliper,
// put the numbers in the block below, render, and check the fit with a test print of each seat before the whole part.

/* [Measured on your parts: replace every value] */
servo_body      = [22.8, 12.4, 22.5];   // SG90-class body: length, width, height below the mounting ears (mm)
servo_ear_span  = 32.3;                 // overall length across the two mounting ears
servo_ear_thick = 2.5;
servo_ear_top   = 15.9;                 // from the bottom of the body to the top face of the ears
servo_hole_gap  = 27.6;                 // distance between the two ear screw holes
horn_hub_d      = 7.2;                  // diameter of the horn's hub
horn_arm_len    = 16.0;                 // from the shaft centre to the end of a single arm
horn_arm_w      = 5.6;                  // width of the arm at the hub
horn_thick      = 1.6;
oled_board      = [27.4, 27.8, 1.6];    // 0.96 inch SSD1306 module: board width, height, thickness
oled_glass      = [25.0, 14.0];         // visible glass: width, height
oled_glass_up   = 5.0;                  // from the bottom edge of the board to the bottom edge of the glass
oled_hole_gap   = [23.0, 23.5];         // mounting holes: horizontal and vertical distance
sonar_board     = [45.5, 20.5, 1.6];    // HC-SR04 board
sonar_can_d     = 16.2;                 // diameter of one transducer
sonar_can_gap   = 26.0;                 // centre to centre of the two transducers
led_d           = 5.1;                  // 5 mm LED

/* [Design choices] */
wall      = 2.4;
clearance = 0.3;      // added around every seat; depends on the printer
plate_w   = 60;       // width of the front plate
plate_h   = 62;       // height of the front plate
tilt_back = 8;        // degrees the face leans back, so a person at a counter looks into it
screw_d   = 2.2;      // M2 clearance
$fn = 48;

// The front plate: openings for the two transducers, the display glass and the LED.
module front_plate() {
    difference() {
        cube([plate_w, wall, plate_h]);
        for (side = [-1, 1])                                   // the transducers look through
            translate([plate_w / 2 + side * sonar_can_gap / 2, -1, plate_h - 13])
                rotate([-90, 0, 0]) cylinder(d = sonar_can_d + 2 * clearance, h = wall + 2);
        translate([(plate_w - oled_glass[0]) / 2 - clearance, -1, 14])   // the window of the display
            cube([oled_glass[0] + 2 * clearance, wall + 2, oled_glass[1] + 2 * clearance]);
        translate([plate_w / 2, -1, 7]) rotate([-90, 0, 0]) cylinder(d = led_d + clearance, h = wall + 2);
        for (sx = [-1, 1], sz = [0, 1])                        // the four screws of the display module
            translate([plate_w / 2 + sx * oled_hole_gap[0] / 2, -1, 14 - oled_glass_up + (oled_board[1] - oled_hole_gap[1]) / 2 + sz * oled_hole_gap[1]])
                rotate([-90, 0, 0]) cylinder(d = screw_d, h = wall + 2);
    }
}

// The foot that sits on the servo horn: a pocket in the shape of a single-arm horn and a hole for the horn screw.
module horn_foot() {
    foot = [plate_w * 0.6, 26, wall + horn_thick];
    difference() {
        translate([(plate_w - foot[0]) / 2, 0, 0]) cube(foot);
        translate([plate_w / 2, foot[1] / 2, -0.01]) {
            cylinder(d = horn_hub_d + 2 * clearance, h = horn_thick + clearance);
            translate([0, -horn_arm_w / 2 - clearance, 0]) cube([horn_arm_len + clearance, horn_arm_w + 2 * clearance, horn_thick + clearance]);
            cylinder(d = screw_d + 0.4, h = foot[2] + 1);      // the horn screw passes through
        }
    }
}

// The whole head bracket. The plate leans back about its bottom edge; two ribs keep it stiff.
module head_bracket() {
    horn_foot();
    translate([0, 0, wall + horn_thick]) rotate([tilt_back, 0, 0]) front_plate();
    for (x = [(plate_w * 0.2), (plate_w * 0.8) - wall])
        translate([x, wall, wall + horn_thick]) rotate([90, 0, 90])
            linear_extrude(wall) polygon([[0, 0], [20, 0], [0, 26]]);
}

// A cradle for the servo in the fixed base: the body drops in, the ears rest on the rim, two screws hold them.
module base_servo_mount() {
    outer = [servo_ear_span + 2 * wall, servo_body[1] + 2 * wall, servo_ear_top];
    difference() {
        cube(outer);
        translate([(outer[0] - servo_body[0]) / 2 - clearance, wall - clearance, -1]) cube([servo_body[0] + 2 * clearance, servo_body[1] + 2 * clearance, outer[2] + 2]);
        for (side = [-1, 1]) translate([outer[0] / 2 + side * servo_hole_gap / 2, outer[1] / 2, outer[2] - 8]) cylinder(d = 1.6, h = 9);   // self-tapping screws of the servo
        translate([outer[0] - wall - 1, outer[1] / 2 - 2.5, -1]) cube([wall + 2, 5, 8]);                                                    // the cable leaves here
    }
}

// Render one part at a time for printing.
part = "head";   // "head" or "base"
if (part == "head") head_bracket(); else base_servo_mount();
