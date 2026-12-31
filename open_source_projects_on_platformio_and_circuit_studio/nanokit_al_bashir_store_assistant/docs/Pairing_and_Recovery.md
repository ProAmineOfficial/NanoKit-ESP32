# Pairing and Recovery - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

How the owner gets control of a new robot, how the shop's computer is linked to it, and how to start again when a code is lost. Not tested on hardware.

## First start

1. Connect the robot to a computer with the USB cable and open the Serial Monitor at 115200 baud **before** it starts (or press RST afterwards: the three values are printed at the first start only).
2. The robot prints three lines that begin with `[OWNER]`:
   - the **pairing code**, eight digits: the owner's key to the robot's device page;
   - the **Wi-Fi password** of the robot's own network;
   - the **token for the shop's computer**: lets the gateway send its cues.
3. Write the three down on paper and keep the paper with the shop's keys. They are made by the chip's random generator and are not shown again. The robot keeps only a salted hash of the pairing code.
4. Join the Wi-Fi network `Al-Bashir-` followed by four characters, with that password, and open `http://192.168.4.1/`.
5. Open "الجهاز", enter the pairing code under "صاحب المحل", and do the first setup in this order:
   - "معايرة حسّاس الحركة" with the robot standing on its final place, untouched for two seconds. The robot also does this by itself at every start; it refuses while it is moved or leans, and then the owner repeats it;
   - "تعلّم المشهد الفارغ" with nobody in front of it. The robot keeps what it learned across restarts. Learn it again whenever the robot or the furniture in front of it was moved. In a build without motion only the direction straight ahead is learned;
   - "إنهاء الإعداد". Until this is pressed the robot greets nobody.

A sign-in lasts 15 minutes without use. Five wrong codes close the sign-in for one minute.

## Linking the shop's computer

1. Give the robot the shop's Wi-Fi: create `firmware/include/secrets.h` with two lines, `#define SHOP_WIFI_SSID "..."` and `#define SHOP_WIFI_PASSWORD "..."`, and upload again. The file is ignored by Git; never commit it. The robot then joins the shop's network and prints its address, for example `http://192.168.1.50`.
2. On the shop's computer, copy [`gateway/.env.example`](../gateway/.env.example) to the gateway's data folder as `.env` and fill in two lines: `AL_BASHIR_ROBOT_URL` with that address and `AL_BASHIR_DEVICE_TOKEN` with the token from the first start.
3. Start the gateway ([Gateway setup](Gateway_Setup.md)). It tells the robot every few seconds that it is there. On the device page "حاسوب المتجر يجيب" appears.

What the token allows: four cue words (`alive`, `thinking`, `reply`, `done`). It cannot move the head, change a setting or read anything the public page does not show.

## The owner's actions

| Button | What it asks the robot to do |
|---|---|
| معايرة حسّاس الحركة | Learn the present position of the base as upright. Refused while the base moves or leans more than 12 degrees |
| تعلّم المشهد الفارغ | Measure the distance in each direction with nobody there |
| توسيط الرأس | Turn the head to the centre |
| إيقاف الحركة / السماح بالحركة | Hold the head still, or allow it again |
| تأكيد بعد ميل شديد | Allow motion again after the base was tipped far and set upright |
| وضع هادئ / إلغاء الوضع الهادئ | Dim the LED and play no sound |
| إغلاق المحل / فتح المحل | After hours: no greeting, no listening; the button answers "closed" |
| إنهاء الإعداد | End the first setup |

Each button sends one name from this list. The page cannot send an angle, a pin or a text, and the firmware would ignore it.

## When a code is lost: recovery by hand

Recovery needs the robot in your hands, which is the proof that you may do it.

1. Disconnect the power.
2. Put the mute switch in its muted position and hold the talk button down.
3. Connect the USB cable with the Serial Monitor open, and keep the button down for three more seconds.
4. The robot makes a new pairing code, a new Wi-Fi password and a new token, prints them once, and needs the first setup again. The old values stop working. Update `.env` on the shop's computer with the new token.

## The owner's password on the shop's computer

That is a different secret, set at the keyboard of that computer with `python -m al_bashir_gateway owner set-password`. Running the command again replaces it and ends every open session. There is no way to read a forgotten password back.
