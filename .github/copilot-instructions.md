<!-- micropython-for-arduino:start -->
# MicroPython Context

## Code Support
`.vscode/settings.json` contains the current Board and Libraries.
- **Board**: `python.analysis.stubPath` (e.g., nano-esp32)
- **Installed Libraries**: `python.analysis.extraPaths`. If there is a folder inside `from foldername import ...`, if a file inside just `import ...`

## Rules
1. **Use Available Code Support**: Always prioritize functions and classes from the installed libraries in `extraPaths`. Do not invent or assume libraries not listed.
2. **Pin Handling**: For external connections, always ask the user for pin details. Use `Pin(number)` for numeric pins (e.g. GPIO 0, 3) or `Pin("A1")` for named pins (e.g., A4, A5). If user said has an error with the pins try to swap the I2C Pins before anything else.
3. **Fallback**: If no Code Support was found, ask the user to install/reinstall the library or regenerate the library code support. Only suggest alternatives or custom implementations if nothing suitable exists in the code support, and always mark it with a comment like `# Nothing found in code support: this function might not exist`.
<!-- micropython-for-arduino:end -->