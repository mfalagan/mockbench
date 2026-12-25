# Language mockup

A throwaway model of `mock` and `bench` on a simulated Pi 5 with simulated time. It settled the design in issues 5 and 12, and its tests are what the real implementation has to pass. It is not a starting point for the real code.

| File | What it is |
|---|---|
| `language.py` | Reads and checks scripts, and `bench save` |
| `core.py` | Runs them, works out the longest time, and simulates the board |
| `saved/` | The functions that come saved on the bench |
| `common.mock` | The same functions, for scripts that run before `bench` exists |
| `bench`, `lint`, `entry` | The commands, the editor's checker, and the SSH entry program |
| `test.py` | All checks. `python3 test.py 1 1500` runs them, with random scripts from seed 1. It needs bash, zsh, fish and dash. |

Not in it: `halt`, `resume`, `load`, `bench stop`, updates, and getting an image back as a file.
