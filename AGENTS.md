# NanoKit ESP32 repository authoring instructions

© 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir

Read [PROJECT_SPECIFICATION.md](PROJECT_SPECIFICATION.md), the relevant area PROJECT_STANDARD.md, and [NanoKit project authoring skill](.agents/skills/nanokit-project-authoring/SKILL.md) before authoring projects. The registry is the source of truth for GPIO and hardware evidence.

- Use PlatformIO & Circuit Studio together in the public-facing section titles; retain stable directory names.
- Use one graduation catalog for universities and institutes, without degree-specific folders.
- Only for ESP32-served embedded web interfaces, follow section 11: visible web_control/, verified filesystem, MIME types, protocol compatibility, buildfs and separate upload guidance. Do not migrate an existing interface without an explicit request.
- Never invent hardware measurements or declare unverified projects complete.
- Run appropriate Genius, index, PlatformIO, filesystem and test checks; report failures and blocked hardware.
- Update this guidance, master specification, affected standards and skill together whenever authoring rules change.
