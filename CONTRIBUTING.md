# Contributing to NanoKit-ESP32

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

Thank you for helping improve NanoKit-ESP32.

This repository is the official educational and professional PlatformIO ecosystem for NanoKit Integrated ESP32. Contributions should be production-ready, educational, complete, and maintainable.

## Contribution Areas

- Add focused examples under `examples_on_platformio_and_circuit_studio/`.
- Add complete applications under `applications_on_platformio_and_circuit_studio/`.
- Share original NanoKit-oriented work under `open_source_projects_on_platformio_and_circuit_studio/`.
- Add academic workspaces under `graduation_projects_for_universities_and_institutes/`.
- Improve docs, tutorials, articles, templates, simulator assets, and shared media.

## Project Standards

- Keep PlatformIO project files scoped to their example or application folder.
- Use PlatformIO, Arduino framework for ESP32, C++, and Markdown for official examples.
- Do not use UMT SDK code or Virtual Register API code in PlatformIO examples.
- Do not add placeholder content as final work.
- Do not leave directories empty when real educational material can be provided.
- Prefer clear README files for every example, application, and template.
- Document NanoKit pin number, ESP32 GPIO number, function, reason for selection, electrical notes, and warnings whenever GPIOs are used.
- Use `docs/hardware/nanokit-integrated-esp32-pinout.md` as the pinout reference.
- Use `docs/software/platformio-example-standard.md` as the example structure and Definition of Done reference.
- Describe hardware once, in `nanokit.yaml`; never edit generated diagrams or the tables between `GENIUS:*` markers by hand.
- Run `python tools/genius/generate.py` before committing (or enable the hook once with `git config core.hooksPath .githooks`); a validation error blocks the commit and the pull request.
- Keep generated guide content inside each project `.genius/` folder.
- Do not commit local build outputs, generated firmware binaries, secrets, or editor caches.

## Example Documentation Checklist

When relevant, examples should include:

- `README.md` with the `GENIUS:PIN_MAP` markers
- `nanokit.yaml` hardware manifest (schema: `tools/genius/README.md`)
- `platformio.ini`
- `src/main.cpp` with pin constants named in the manifest `symbol:` fields
- `docs/Wiring.md` with the `GENIUS:CONNECTION_TABLE` markers
- `docs/Implementation_Guide.md` (algorithm, flowchart, pseudocode, components, testing, troubleshooting, learning notes, exercises)
- Generated `images/circuit-view.svg`, `images/connection-diagram.md`, `images/system-diagram.md`, and `.genius/` reports (run `python tools/genius/generate.py`)
- PDF-ready documentation structure

## Definition of Done

A contribution is complete only when:

- Code works or the documentation-only scope is explicit.
- PlatformIO builds successfully for firmware examples.
- Documentation exists.
- Wiring exists where hardware is used.
- Pin mapping exists where hardware is used.
- Algorithm, flowchart, and pseudocode exist where useful.
- Testing instructions exist.
- Troubleshooting notes exist.
- Learning notes or exercises exist for educational examples.
- A beginner can understand the project without external resources.

## Existing Content Rule

When the repository already contains content:

- Do not overwrite existing work without a clear reason.
- Analyze the current structure first.
- Build on top of what exists.
- Improve documentation and educational value.
- Preserve compatibility unless a change is intentionally documented.

## License of Contributions

NanoKit-ESP32 is licensed under the GNU Affero General Public License v3.0 only (`LICENSE`), with the additional section 7 terms in `NOTICE` (copyright and author notice, marking of modified versions, no trademark rights in the NanoKit, Pro_Amine and UMT names). By opening a pull request you agree that your contribution is licensed under the same terms. Every new source file starts with:

```cpp
// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
```

## Pull Requests

Before opening a pull request, make sure the relevant example or application has a README, builds locally where possible, and includes only source, docs, tests, assets, or templates needed by the project.
