# Results Sheet - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

A blank form for the experiments of the [Implementation Guide](Implementation_Guide.md#experimental-method). **Every result cell is empty on purpose.** Fill it with what you measured on your robot, with the date and the conditions. Do not copy a number from the reference implementation, from the computer experiment or from another group: none of them is a measurement of your robot.

## Conditions

| Item | Your entry |
|---|---|
| Date and place | |
| Students present | |
| Board, servo, display, sensors (exact models) | |
| Supply (model, rated current) | |
| Firmware commit and build switches (`AL_BASHIR_BENCH_MOTION`, `AL_BASHIR_BENCH_AUDIO`) | |
| Thresholds changed from the reference values | |
| Counter surface, room temperature, background noise | |

## E1 - Ranging accuracy

**Procedure:** A flat board at 20, 40, 60, 80, 100 and 120 cm by tape measure, ten readings each.

**Metric:** Mean error and spread per distance. **Acceptance limit:** State them; mean error within 3 cm is the working target.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## E2 - Unknown is not zero

**Procedure:** Point the sensor into the open room; then unplug ECHO.

**Metric:** Reported range. **Acceptance limit:** Unknown in both cases, never a number.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## E3 - Presence and single greeting

**Procedure:** With the empty scene learned, walk up 20 times, stay 10 s, leave.

**Metric:** Greetings per approach; time from arrival to greeting. **Acceptance limit:** Exactly one per approach; state the time.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## E4 - False greetings

**Procedure:** Leave the robot alone for one hour with people passing beyond 120 cm.

**Metric:** Greetings without a person in range. **Acceptance limit:** State the number; target 0.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## E5 - Head motion

**Procedure:** Record the servo pulse and a video of the head for 20 turns.

**Metric:** Pulse width against commanded angle; reached angle by protractor; time per turn. **Acceptance limit:** State all three; no contact with an end stop.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## E6 - Supply under load

**Procedure:** Measure the 5 V at the servo and the total current at rest, during a turn and with the head held.

**Metric:** Lowest voltage; three currents. **Acceptance limit:** No restart of the board; choose the supply from these values.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## E7 - Base motion classes

**Procedure:** At rest; one tap; a vibrating phone on the counter for 10 s; lift one side by 10 and by 30 degrees; turn the base by hand. Ten repeats each.

**Metric:** Confusion table of applied motion against reported class; time to the report. **Acceptance limit:** State the table; no class reported at rest.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## E8 - The robot's own noise

**Procedure:** Let the head turn 50 times and, with sound on, play a clip 20 times, on a quiet counter.

**Metric:** Events reported as outside motion. **Acceptance limit:** State the number; target 0.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## E9 - Warm air

**Procedure:** Warm the sensor with moving warm air beside a reference thermometer, then let it cool.

**Metric:** Reading against reference; time until warm is reported and cleared. **Acceptance limit:** Warm only after 60 s above the threshold.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## E10 - Answers from the list

**Procedure:** Ask 30 prepared questions in each language against the demonstration list.

**Metric:** Share of correct product, price and shelf; quantities told. **Acceptance limit:** State the share; quantities told must be 0.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## E11 - Privacy of the microphone

**Procedure:** In a build with sound on, watch the loudness number in every state while speaking.

**Metric:** States in which the number changes. **Acceptance limit:** Only while the talk button holds the listening state and the mute switch is off.

| Run | Condition | Measured value | Note |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

| Summary | Your entry |
|---|---|
| Mean and spread | |
| Limit met? (yes / no, with the reason) | |
| What you would change | |

## Confusion table for E7

Applied motion in the rows, reported class in the columns. Enter counts out of ten repeats.

| Applied \ Reported | rest | knock | shaking | tilt | severe tilt | rotation |
|---|---|---|---|---|---|---|
| at rest | | | | | | |
| one tap | | | | | | |
| vibration for 10 s | | | | | | |
| lifted 10 degrees | | | | | | |
| lifted 30 degrees | | | | | | |
| turned by hand | | | | | | |

## Computer experiment beside the bench

`test/experiment_traces.cpp` prints what the firmware decides for synthetic signals. Copy its table into the chapter on verification of the implementation, labelled as synthetic. When you have recorded real traces, add them to that program and report both tables side by side.

| Trace | Synthetic: decided | Your recording: decided | Agreement |
|---|---|---|---|
| | | | |
| | | | |
| | | | |
| | | | |
