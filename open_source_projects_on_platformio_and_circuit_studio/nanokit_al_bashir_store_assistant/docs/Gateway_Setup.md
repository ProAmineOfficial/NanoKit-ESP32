# Gateway Setup - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

The gateway is a small program for the computer in the shop. It keeps the shop's list, answers typed questions from it, tells the owner when stock runs low, and sends the robot its cues. It needs Python 3.10 or newer and nothing else: no package, no account, no key, no internet connection.

Tested on a computer with its own test suite and in a desktop browser. Not tested together with a real robot.

## The no-key demonstration

```bash
cd open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/gateway
python -m al_bashir_gateway demo
```

The program prints an address and an owner password that is valid for this run only. Open `http://127.0.0.1:8765/` on the same computer.

1. **"اكتشف البشير"** and the next four sections are the demonstration that needs nothing: the written dialogue, the shop with four invented products, the simulated base, the owner's demonstration and the power paths. The header says "عرض تجريبي".
2. **"اسأل البشير"**: the header changes to "حاسوب المتجر · قائمة المتجر". Type `سيارة حمراء`, or choose English and type `do you have the red car?`. The answer names the price and the shelf. Ask `how many are left?`: no number is told. Ask `Who invented you?`: the reviewed sentence comes back.
3. **"الجهاز"** → "صاحب المحل": enter the printed password. The real list appears with its quantities. Press "بيع 1" on the red car: it goes from 4 to 3, its reorder level, and the private notice "تنبيه للمالك" appears. Sell until it is empty, add 5, sell 2: the notices are low, empty, and low again, with one line in between saying that the stock is back.
4. **Import**: choose a CSV or XLSX file in the format below. The page shows what would change and writes nothing until "تطبيق على قائمة المتجر" is pressed. "تراجع عن آخر استيراد" brings the list before it back.

Stop the program with Ctrl+C. The demonstration's folder is deleted.

## For a real shop

```bash
python -m al_bashir_gateway owner set-password      # typed at this keyboard, at least 10 characters
python -m al_bashir_gateway import my_stock.xlsx    # shows the changes and asks before writing
python -m al_bashir_gateway serve
```

The shop's data is kept in the **data folder**, outside the repository: `.al_bashir_gateway` in your home folder (on Windows `%USERPROFILE%\.al_bashir_gateway`), or the folder named by the environment variable `AL_BASHIR_DATA_DIR`. It holds `store.sqlite3` (the list and the notices), `owner.json` (the salted hash of the password) and, if you create it, `.env`. Back this folder up; never put it into Git.

### The stock file

One sheet, or one CSV file in UTF-8, with exactly these nine columns in this order:

| sku | name_ar | name_fr | name_en | price | currency | qty | reorder_at | shelf |
|---|---|---|---|---|---|---|---|---|
| CAR-01 | سيارة حمراء | Voiture rouge | Red car | 1500 | DZD | 4 | 3 | A1 |

"نموذج CSV لـ Excel" on the demonstration's "المخزون" page saves a file in this format. The rules: at most 200 products and 1 MB; every cell filled, at most 80 characters; values only. A file with a formula, a link, a macro, merged cells, a second sheet, a control character, `<` or `>`, or a cell that starts with `=`, `+`, `-` or `@` is refused as a whole, with the number of the row. A file replaces the whole list in one step or changes nothing. Importing the same file twice changes nothing.

### Who may do what

| Request | From the shop's computer | From another device (`--lan`) |
|---|---|---|
| Web Control, public questions | yes | yes |
| Owner sign-in, stock, notices, import | yes, with the password | no |
| Voice | yes, when configured | no |

`python -m al_bashir_gateway serve --lan` lets phones on the shop's network ask questions at the computer's address. The network is not encrypted, so the owner's pages stay on the computer itself.

### Settings

Copy [`gateway/.env.example`](../gateway/.env.example) to the data folder as `.env`. Every line is optional.

| Setting | Default | Meaning |
|---|---|---|
| `AL_BASHIR_HOST`, `AL_BASHIR_PORT` | `127.0.0.1`, `8765` | Where the gateway listens |
| `AL_BASHIR_ROBOT_URL`, `AL_BASHIR_DEVICE_TOKEN` | empty | The robot's address and its token ([Pairing and recovery](Pairing_and_Recovery.md)). Empty: nothing is sent to a robot |
| `AL_BASHIR_STALE_AFTER_DAYS` | `14` | After this many days without a change, product answers ask the customer to confirm with the staff |
| `AL_BASHIR_VOICE_PROVIDER` and the four values after it | `none`, empty | Optional voice, below |

## What the robot is told

With a robot address and token set, the gateway sends the robot four words and nothing else: `alive` every three seconds, `thinking` when a question arrives, `reply` when the answer is ready, and `done`. The robot chooses its own face, light and head position for each. No text of a customer, no angle and no pin name travels to the robot.

The gateway also reads the robot's own report every three seconds and writes a **private notice for the owner** when the base shakes for a while without the robot's own doing ("cause unknown, please check"), when the air near it stays warm ("this is not a fire detector"), and when someone stands in front of it while the shop is closed. Nothing is announced to the public.

## Optional voice through the OpenAI API

**Status: written from the provider's API reference and not run.** This delivery had no key and no permission for paid use, so no request was sent. Treat it as untested until you tried it.

What it does: on the shop's computer, the page records while "اضغط مطوّلاً للتحدّث" is held (at most 12 s), the gateway sends the recording to the provider to get its text, answers that text from the shop's list exactly as it answers a typed question, and sends the answer to the provider to get it spoken. No model writes the answer.

To enable it, put these five lines into `.env` in the data folder:

```text
AL_BASHIR_VOICE_PROVIDER=openai
OPENAI_API_KEY=            your own key
AL_BASHIR_OPENAI_STT_MODEL=   a speech-to-text model
AL_BASHIR_OPENAI_TTS_MODEL=   a text-to-speech model
AL_BASHIR_OPENAI_TTS_VOICE=   one of that model's voices
```

- Take the two model names and the voice from the provider's current documentation. They have no default here because providers retire models. On 2026-12-31 the provider's reference showed examples with `gpt-transcribe` for speech to text and `gpt-4o-mini-tts` with the voice `ash` for text to speech; check that these still exist and what they cost before you use them.
- Every recording is paid by the owner of the key. The gateway accepts at most 60 recordings per hour.
- A recording leaves the shop and goes to the provider. Tell your customers, as the law of your place requires. [Privacy](Privacy.md)
- The key stays in that one file on that one computer. It is never in the firmware, in Web Control or in this repository.
- GitHub Models was retired on 30 July 2026. Nothing in this project uses it.

## Tests

```bash
cd gateway
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```
