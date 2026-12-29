# Directory Names: Migration of 2026-12-29

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

On 2026-12-29 the four project directories of this repository were renamed so that each directory carries the
same name as its public section title. Nothing inside them was renamed, moved or removed: every project keeps
its folder name, its files and its history (`git log --follow` shows it).

| Section title | Former directory | Directory now |
|---|---|---|
| Examples on PlatformIO & Circuit Studio | `examples_on_platformio/` | `examples_on_platformio_and_circuit_studio/` |
| Applications on PlatformIO & Circuit Studio | `applications_on_platformio/` | `applications_on_platformio_and_circuit_studio/` |
| Open Source Projects on PlatformIO & Circuit Studio | `open_source_projects/` | `open_source_projects_on_platformio_and_circuit_studio/` |
| Graduation Projects for Universities and Institutes | `graduation_projects/` | `graduation_projects_for_universities_and_institutes/` |

## What happens to links that already exist

| Kind of link | Example with a former name | What happens | What to do |
|---|---|---|---|
| Circuit Studio deep link | `.../circuit-studio/#applications_on_platformio/smart_home_touch_control` | Keeps working. The page opens the project and corrects the address to the current name. | Nothing. New links should use the current name. |
| Link inside this repository | `[Smart Home](applications_on_platformio/smart_home_touch_control/README.md)` | All of them were updated in the same change, in the README, the 22 translations, the catalogs, the documents and the generated files. | Nothing. |
| GitHub link to a file or folder on the `main` branch | `github.com/ProAmineOfficial/NanoKit-ESP32/tree/main/open_source_projects/...` | Stops working: GitHub answers "404" for a path that no longer exists on the branch. | Replace the directory name with the one from the table. |
| GitHub link pinned to a commit or tag from before the change | `.../blob/9d11f64/examples_on_platformio/...` | Keeps working, and shows the file as it was at that commit. | Nothing, unless the current version is wanted. |
| Raw file link on `main` | `raw.githubusercontent.com/ProAmineOfficial/NanoKit-ESP32/main/graduation_projects/...` | Stops working. | Replace the directory name. |
| Firmware published on the site | `.../firmware/examples_on_platformio/touch_sensor/flash.json` | The folder on the site follows the directory name, so the former address is gone after the next deployment. Circuit Studio reads the list `firmware/index.json` and is not affected. | Replace the directory name. |
| Circuit view published on the site | `.../circuit-studio/views/examples_on_platformio/touch_sensor/circuit-view.svg` | As above. | Replace the directory name. |
| A local clone | `D:\...\NanoKit-ESP32\examples_on_platformio\...` | `git pull` moves the folders. A PlatformIO build folder (`.pio/`) that was inside a former directory is not tracked by Git and stays behind in an otherwise empty former directory. | Delete the leftover former directories after the pull; PlatformIO builds again in the new place. |
| A fork or an open pull request made before the change | | Git follows the renames when it merges; a new file added under a former directory by the other side stays in that former directory. | Move such files into the directory from the table. |

## Windows: long paths

The new names are up to 31 characters longer. The longest file path in the repository is 140 characters,
measured from the repository folder. Windows without long-path support stops at about 260 characters for the
whole path, and PlatformIO adds its own folders under `.pio/` while it builds. Keep the clone in a short
folder (for example `D:\GitHub\NanoKit-ESP32`), and if Git or PlatformIO reports that a file name is too long,
switch long paths on once:

```bash
git config --global core.longpaths true
```

Whether a build on Windows reaches the limit was not measured for this change; the builds on GitHub Actions
run on Linux, where the limit does not exist.

## Rule from here on

The four directory names, the category identifiers written by the generators, the anchors and the addresses
are stable. Change one only when the owner asks for it explicitly, and then add a mapping like this one and an
alias for links that can be kept alive.
