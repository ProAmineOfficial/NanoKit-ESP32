# test/

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

`test_logic.cpp` checks the five logic headers on a computer: range and presence, the head limiter, the climate monitor, the motion classifier and the state machine. It needs a C++17 compiler and nothing else.

```bash
g++ -std=c++17 -Wall -Wextra -Werror -I ../include test_logic.cpp -o test_logic && ./test_logic
```

The sensor readings in these tests are synthetic: sine waves, steps and constants written to exercise one rule each. A passing test is a statement about the code. It is not a measurement and it does not show that a part works.
