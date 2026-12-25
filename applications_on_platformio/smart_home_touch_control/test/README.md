# Tests

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar**

- `mock_board.py` serves the page from `web_control/` and answers the same API as the firmware, so the interface can be developed and tried on a computer: `python test/mock_board.py`, then open `http://localhost:8080`. `POST /mock/touch` imitates a touch pad.
- The bench tests for the real hardware are the ten steps in [`docs/Implementation_Guide.md`](../docs/Implementation_Guide.md).

The touch state machine could be moved into a small library and unit-tested with recorded readings; that is left as future work.
