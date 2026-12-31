# Local Vibration Monitoring - what one sensor on one counter can know

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

Al-Bashir has an MPU-6050 screwed to its base. This page explains what the firmware makes of its numbers, and why it is so careful with words. The classes and thresholds below are in `firmware/include/motion_classifier.h` and were tested on a computer with synthetic samples. **They were never tried on a real counter: every threshold is a starting value.**

## What is measured

A hundred times per second the sensor gives three accelerations and three rotation rates. The firmware first learns what "standing upright and still" looks like (calibration), then describes every later sample against that.

| Quantity | How it is made | Meaning |
|---|---|---|
| Lean | The angle between the present direction of gravity and the calibrated one | How far the base is tipped |
| Rotation rate | The size of the rotation rate after the resting offset was removed | How fast the base is being turned |
| Vibration | The size of the acceleration without gravity, as the root mean square over the last 250 ms | How much the base shakes |

## The classes

| Class | Rule (starting values) | What the robot does |
|---|---|---|
| rest | none of the rules below | nothing |
| knock | one peak of at least 0.25 g that dies away | nothing. One bump is not a reason to speak |
| shaking | vibration of at least 0.035 g with new energy for 1.5 s | a private notice to the owner |
| tilt | lean of at least 8 degrees for 0.8 s | holds the head still, says that it leans |
| severe tilt | lean of at least 25 degrees for 0.5 s | holds the head still, asks for a level place, waits for the owner |
| rotation | turning at 60 degrees per second or more for 0.15 s | shows a dizzy face, says so |
| recovery | back under 5 degrees and quiet for 1.5 s | says once that it stands well |
| unavailable, uncalibrated | no valid sample for 0.5 s; no accepted calibration | says nothing about the base |

## Its own noise

The servo and the speaker are in the same housing and shake the same sensor. Before each sample the firmware tells the classifier whether the head is turning, has stopped within the last quarter second, or a clip is playing. In those moments, and for 0.4 s after them, shaking must last 4 s instead of 1.5 s before it counts, and an event that still arises is marked as having happened during the robot's own activity. The gateway writes no notice for such an event. What shook during the robot's own activity is not carried over into the quiet time after it. How well this separation works on a real robot is one of the first things to measure.

## Why it never says "earthquake"

One sensor on one counter measures that counter. A lorry outside, a slammed door, a customer leaning on the table, a child tapping the robot and a real tremor all arrive as the same thing: acceleration of this base. Telling them apart takes many calibrated stations, their timing against each other, and people who are responsible for the result. A shop robot that announced an earthquake would be wrong almost every time it spoke, and dangerous the one time someone believed it.

So the rule is fixed in the code and in the sentences:

- To the public the robot speaks only about itself: it leans, it is being turned, it stands again.
- Lasting vibration is a **private notice to the owner**: "رصدت اهتزازاً مستمراً في قاعدة الروبوت. السبب غير معروف. يرجى التحقق."
- No sentence of the robot names a cause, tells anyone to leave, or calls anyone. A repository test fails if such a word appears in its sentences.
- The robot never moves its servo to balance itself.

For real emergencies, follow the official warning services and the instructions of the authorities of your country. This robot is not one of them.

## An experiment for the classroom

1. With the robot at rest, note lean and vibration from the device page for one minute. That is the noise floor of your counter.
2. Tap the base once. Does the class become knock, and return to rest?
3. Rub the counter with a vibrating phone for five seconds. After how long does shaking appear?
4. Let the head turn and watch the vibration. Is it marked as the robot's own?
5. Change one threshold in `motion_classifier.h`, repeat, and write down what changed. State which values are yours and that they hold for your counter only.
