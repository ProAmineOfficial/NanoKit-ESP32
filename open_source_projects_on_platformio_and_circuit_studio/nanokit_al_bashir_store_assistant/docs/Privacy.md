# Privacy - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

A robot with a microphone and a distance sensor in a shop is watched by the people it serves. These are the rules it is built to, where each one is enforced, and where the limits are. **Stated plainly: the rules are implemented in code and tested on a computer; they were not checked on the robot.**

## The microphone

- **No always-on microphone, no wake word.** The firmware allows the microphone only in the state Listening, which is entered only by the talk button and ends when the button is released, after 8 s at the latest (`robot_logic.h`, `wantCapture`).
- **A visible mute switch.** With the switch on, the status LED is red in every state and Listening cannot be entered; switching it on during Listening ends it at once.
- **What the firmware does with sound today:** in a build with `AL_BASHIR_BENCH_AUDIO=1` it reads a loudness number, to show that the microphone works. It stores no sound and sends none. The delivered build does not start the microphone at all.
- **Software mute and hardware mute.** As drawn in the manifest the firmware reads the switch and obeys it. If the firmware were faulty, a one-pole switch would not stop the microphone. A two-pole switch whose second pole opens the microphone's 3.3 V wire does. Use that where the promise matters.
- **Typing instead of speaking** always works and never touches the microphone.

## Optional voice on the shop's computer

Off unless the owner sets the provider, his own key, two model names and a voice ([Gateway setup](Gateway_Setup.md)). When it is on:

- the page records only while its button is held, at most 12 s, from the microphone of the shop's computer, and closes the microphone again;
- the recording goes from the gateway to the provider, which is then outside the shop: customers must be told so, in the way the law of the place requires;
- the gateway keeps neither the recording nor its text: both live in one request and are gone when it ends, and nothing is written to a log;
- the words of the answer are still made from the shop's list by the gateway. The provider only turns speech into text and text into speech.

This path was written and **not run**.

## People

- The ultrasonic sensor measures a distance. The robot knows that something stands near it, not who. There is no camera, no face or voice recognition, no enrolment, no identifier of a person anywhere in the code.
- The greeting counter counts greetings since the start. It is not a count of customers and is not stored.
- What one customer asked is remembered for the follow-up question only ("how much is it?"), for at most two minutes, in the memory of the gateway. It is dropped when the page is closed and when the robot reports that the person left. It is never written to disk.
- The robot does not judge moods and does not describe people.

## The shop's data

| Data | Where it lives | Who sees it |
|---|---|---|
| The list of products with quantities and reorder levels | A SQLite file in the gateway's data folder on the shop's computer | The signed-in owner. A customer hears name, price, shelf, available or not |
| Stock notices and the robot's reports to the owner | The same file | The signed-in owner |
| The owner's password | Only a salted PBKDF2 hash, in the same folder | Nobody |
| A voice key, if the owner uses one | The `.env` file in the same folder, or the environment of that computer | The gateway |
| The robot's pairing code | Only a salted hash in the board's own storage | Nobody. It is printed once on the USB cable |

That data folder is outside the repository (`.al_bashir_gateway` in the user's home folder, or `AL_BASHIR_DATA_DIR`). Nothing of a real shop belongs in GitHub or in Circuit Studio. The repository holds only the demonstration list with four invented products.

## Limits to know

- Web Control on the robot uses plain HTTP inside the robot's own password-protected Wi-Fi. Someone who has that Wi-Fi password can read what passes, including the pairing code at the moment the owner signs in.
- The gateway answers the shop's computer only, unless it is started with `--lan`. Then public questions cross the shop's network unencrypted; the owner's pages still answer only on the computer itself.
- The board's storage is not encrypted. Someone who takes the board and reads its flash can read its Wi-Fi password and token and can try all 100 million pairing codes against the hash. Physical possession of the robot is control of the robot.
- The Serial Monitor shows the pairing code, the Wi-Fi password and the token at the first start. Do not share a screenshot or a log of that start.
