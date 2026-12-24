#!/usr/bin/env python3
# © 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Generate editable academic starter documents for all graduation projects."""
from pathlib import Path
from docx import Document
from docx.shared import Pt
from pptx import Presentation
from pptx.util import Inches, Pt as SlidePt

ROOT = Path(__file__).resolve().parents[1]
CREDIT = "© 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir"
PROJECTS = [
  [
    "01_line_following_robot",
    "Line-Following Mobile Robot",
    "Follow a black line using reflectance sensors and proportional steering.",
    "3-channel 3.3 V reflectance sensor array; TB6612FNG dual motor driver; two geared DC motors; 2WD chassis; regulated logic supply; fused motor battery; switch",
    "Normalize reflectance readings; calculate weighted line error; use proportional steering; stop when line is lost.",
    "Mean absolute lateral error, lap completion rate, recovery behavior",
    "Compare P and PID control at different speeds."
  ],
  [
    "02_obstacle_avoidance_robot",
    "Ultrasonic Obstacle-Avoidance Robot",
    "Navigate an indoor course by scanning left and right before choosing a clear path.",
    "HC-SR04 or 3.3 V compatible ultrasonic module; 5 V echo level shifter if required; SG90-class servo; TB6612FNG; 2WD chassis; motors; fused battery; separate servo supply",
    "Stop on close or invalid front reading; scan left and right; select the clearer direction only when safe; otherwise remain stopped.",
    "Collision count, minimum clearance, completion time",
    "Compare fixed and adaptive clearance thresholds."
  ],
  [
    "03_vision_lane_following_robot",
    "Camera-Based Lane-Following Robot",
    "Follow lane markings on a miniature road; stop when confidence is low.",
    "Separate ESP32-CAM or suitable camera/vision processor with OV2640 and supported memory; NanoKit ESP32 motor controller; TB6612FNG; chassis; motors; regulated supplies; physical stop switch",
    "Camera node extracts lane center and confidence; send bounded signed error to NanoKit; reject stale frames; proportional or PID steering.",
    "Cross-track error, frame latency, missed lane rate, safe stop time",
    "Compare threshold-based vision with a compact segmentation model."
  ],
  [
    "04_maze_mapping_robot",
    "Maze-Mapping and Navigation Robot",
    "Explore a small grid maze and compare navigation strategies.",
    "2WD chassis; encoders; front/side ToF or ultrasonic sensors; TB6612FNG; battery; physical stop switch",
    "Use occupancy observations, track grid pose, choose unvisited free cells, then plan a route with BFS; stop on uncertain pose.",
    "Cells mapped, path length, localization error, collisions",
    "Compare wall following and BFS with sensor noise."
  ],
  [
    "05_cnc_xy_plotter",
    "Two-Axis CNC Pen Plotter",
    "Draw vector paths with a low-energy XY plotter and pen lift.",
    "Two NEMA17-class steppers; two compatible STEP/DIR drivers; mechanical XY frame; endstops; pen-lift servo; fused motor supply; hardwired emergency stop",
    "Convert mm to steps, interpolate straight segments, enforce travel limits and homing, and lift pen on fault.",
    "Position error, repeatability, line straightness",
    "Compare interpolation and acceleration profiles."
  ],
  [
    "06_cnc_digital_twin",
    "Three-Axis CNC Digital Twin and Motion Supervisor",
    "Visualize three-axis motion and validate toolpaths without a cutting tool.",
    "NanoKit ESP32; optional three stepper drivers, endstops and low-energy test frame; physical emergency stop; no spindle or laser in baseline",
    "Validate bounded XYZ targets; reject unsupported G-code; simulate motion and compare planned versus measured positions.",
    "Rejected unsafe paths, position deviation, simulated cycle time",
    "Compare trapezoidal and jerk-limited trajectory models."
  ],
  [
    "07_smart_greenhouse",
    "Smart Greenhouse and Irrigation Controller",
    "Monitor temperature and soil moisture and propose irrigation decisions.",
    "Capacitive soil moisture sensor with safe 3.3 V output; SHT31-class I2C sensor; low-voltage pump; MOSFET driver with flyback protection; water-level sensor; regulated supply",
    "Calibrate moisture; apply hysteresis, maximum runtime and dry-run interlocks; log environmental measurements.",
    "Water use, moisture stability, false activations",
    "Compare hysteresis with model-based watering."
  ],
  [
    "08_industrial_condition_monitor",
    "Industrial Motor Condition Monitoring",
    "Measure vibration trends and flag anomalies on a low-voltage bench motor.",
    "MPU6050 or suitable accelerometer; low-voltage motor test rig; temperature sensor; optional microSD; isolated power as appropriate",
    "Remove baseline acceleration; compute window RMS and trend; flag sustained anomalies; keep advisory only.",
    "RMS repeatability, false alarm rate, detection latency",
    "Compare RMS features with FFT-based anomaly detection."
  ],
  [
    "09_smart_energy_monitor",
    "Smart Low-Voltage Energy Monitoring",
    "Estimate DC energy consumption and display time-series data.",
    "INA219-class DC current/voltage sensor within rated range; fused isolated low-voltage source; resistive test load; optional OLED; no direct mains connection",
    "Sample voltage/current, integrate power over time, flag invalid readings and compare against a reference meter.",
    "Power error, accumulated energy error, sample loss",
    "Compare rectangular and trapezoidal numerical integration."
  ],
  [
    "10_smart_conveyor_sorter",
    "Smart Conveyor and Object Sorting System",
    "Sort objects on a low-energy miniature conveyor using color or distance sensing.",
    "Low-voltage conveyor; TCS34725-class color sensor; optical presence sensor; servo diverter; motor driver; guarded mechanism; emergency stop",
    "Detect item, classify color after calibration, assign destination, enforce separation and stop on jam.",
    "Sorting accuracy, throughput, jam detection",
    "Compare color thresholds and calibrated classifiers."
  ]
]
FIELDS = ["University / Institute: [name]", "Department: [name]", "Qualification: [name]", "Academic year: [year]", "Student(s) / team: [names]", "Supervisor(s): [names]"]
for slug, title, goal, bom, algorithm, metrics, research in PROJECTS:
    target = ROOT / slug / "academic"
    target.mkdir(exist_ok=True)
    d = Document()
    d.styles["Normal"].font.size = Pt(11)
    d.add_heading(title, 0)
    for field in FIELDS:
        d.add_paragraph(field)
    d.add_paragraph("Reference project: " + CREDIT)
    for h, t in [
        ("Abstract", "[Write after your experiments.]"),
        ("1. Problem and objectives", goal),
        ("2. Literature review", "[Compare existing methods with citations.]"),
        ("3. Hardware and materials", bom + "\nProposed only. Verify revisions, ratings and wiring."),
        ("4. Architecture and implementation", algorithm + "\n[Insert validated diagrams and explain your own implementation.]"),
        ("5. Experimental methodology", "Record test conditions, sample sizes and acceptance criteria. Metrics: " + metrics),
        ("6. Results and discussion", "[Insert real measured results, tables, uncertainty and limitations.]"),
        ("7. Research extension", research),
        ("8. Conclusion and future work", "[Summarize your own findings.]"),
        ("References and appendices", "https://github.com/ProAmineOfficial/NanoKit-ESP32\n[Add primary datasheets, literature and source attributions.]"),
    ]:
        d.add_heading(h, 1)
        d.add_paragraph(t)
    d.save(target / "Graduation_Report.docx")
    p = Presentation()
    p.slide_width = Inches(13.333)
    p.slide_height = Inches(7.5)
    for h, t in [
        (title, "\n".join(FIELDS)),
        ("Problem and objective", goal),
        ("Hardware and materials", bom.replace("; ", "\n")),
        ("System architecture", "[Insert Genius / Circuit Studio diagram after validation.]"),
        ("Algorithm and control", algorithm),
        ("Safety and validation", "Hardware blocked until electrical review.\nDemonstration uses synthetic inputs only."),
        ("Experimental method", metrics),
        ("Measured results", "[Insert measured results and charts. Do not invent data.]"),
        ("Research extension", research),
        ("Conclusion and questions", "[Summarize your contribution and limitations.]"),
    ]:
        slide = p.slides.add_slide(p.slide_layouts[1])
        slide.shapes.title.text = h
        body = slide.placeholders[1].text_frame
        body.clear()
        for j, line in enumerate(t.split("\n")):
            para = body.paragraphs[0] if j == 0 else body.add_paragraph()
            para.text = line
            para.font.size = SlidePt(22)
        footer = slide.shapes.add_textbox(Inches(.5), Inches(7.05), Inches(12), Inches(.3))
        footer.text_frame.text = CREDIT
        footer.text_frame.paragraphs[0].font.size = SlidePt(10)
    p.save(target / "Graduation_Defense.pptx")
    print(target)
