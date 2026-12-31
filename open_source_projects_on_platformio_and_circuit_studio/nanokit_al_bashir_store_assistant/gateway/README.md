# Al-Bashir - Local Gateway

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

The service for the shop's computer: the shop's list in SQLite, typed questions answered from it without any key, the owner's stock pages and private notices, and the cues for the robot. Python 3.10 or newer, standard library only.

```bash
python -m al_bashir_gateway demo                  # try it: invented products, everything deleted at the end
python -m al_bashir_gateway owner set-password    # the owner's password, typed at this keyboard
python -m al_bashir_gateway import stock.xlsx     # put a stock file in place, after a preview
python -m al_bashir_gateway serve [--lan]         # run it for the shop
```

[Gateway setup](../docs/Gateway_Setup.md) explains each step, the stock file and every setting.

| Module | What it does |
|---|---|
| `catalog.py` | The list: the public view without quantities, the owner's view, replacing a list as a whole, one step back, notices |
| `alerts.py` | When a change of stock deserves a notice: low, empty, restocked |
| `importer.py` | Reads CSV and one-sheet XLSX files as untrusted data; preview first, write on confirmation |
| `dialogue.py` | The answers: reviewed sentences and facts from the list; never a quantity; one short memory per customer |
| `text.py` | One plain form for Arabic, French and English text, for comparing |
| `auth.py` | The owner's password as a salted PBKDF2 hash, sessions, a lock after wrong tries |
| `server.py` | HTTP: Web Control, the public questions, the owner's pages on this computer only |
| `robot_link.py` | The four cue words for the robot |
| `watch.py` | Stays in touch with the robot; turns three of its reports into private notices |
| `providers/openai_voice.py` | Optional speech to text and text to speech. **Written, not run** |
| `config.py` | Settings; the data folder outside the repository |

The sentences are in [`../resources/`](../resources/): `reviewed/` holds what the owner reviewed in his demonstration, `pending_review/` what was written for this delivery and still needs his reading.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

The tests run on one computer, without a robot, a key or a network. They cover the notice sequence 4, 3, 2, 0, 5, 3; files that must be refused; that no answer to a customer holds a quantity or a notice; that one customer never gets another's context; that a product's name cannot change an answer; that only the four cue words ever reach the robot; and the owner's sign-in.
