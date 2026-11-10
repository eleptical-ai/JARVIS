# JARVIS Windows tools setup

This setup enables local tools in the JARVIS desktop client. Run PowerShell as your normal user (administrator may be needed for Tesseract installation).

## Python packages

```powershell
py -m pip install --upgrade openpyxl python-docx Pillow pytesseract pyautogui
```

## OCR engine (required for OCR)

`pytesseract` is a Python wrapper, not the OCR engine itself. If Windows Package Manager is installed:

```powershell
winget install --id UB-Mannheim.TesseractOCR -e
```

Close and reopen JARVIS after installation. If Tesseract was installed to a non-standard path, configure `pytesseract.pytesseract.tesseract_cmd` in `desktop/windows_tools.py` to the actual `tesseract.exe` path.

## Current local tools

- **Open app**: launches only Notepad, Calculator, Paint, File Explorer, or Task Manager; asks before launch.
- **Open website**: opens only allow-listed HTTPS sites; asks before launch.
- **Keyboard shortcut**: sends a small allow-list of common shortcuts to the currently focused window; asks before sending. Confirm the active window before approval.
- **Inspect Office/text files**: read-only previews of XLSX/XLSM/CSV/DOCX/TXT/MD.
- **Edit Excel cell**: only XLSX; asks for confirmation and writes a timestamped backup first. Formula-like values are stored as literal text. XLSM macro-enabled files are read-only.
- **OCR image**: PNG/JPG/BMP/TIFF, bounded file size and execution time; requires Tesseract.

Hindi OCR needs the Tesseract Hindi language data (`hin.traineddata`) installed; `eng+hin` will fail if either language pack is missing.

The cloud gateway does not import or expose these local Windows tools. There is no arbitrary shell, PowerShell, arbitrary Python, hidden remote desktop, or unattended destructive action. This is an initial safe allow-list, not a claim that every Windows GUI workflow is automated.

## Limits

The CI job can compile the desktop code and run unit tests, but it cannot test real Excel/Word installations, GUI automation, microphone permissions, or OCR engine availability on your PC. The packaged EXE is unsigned; SmartScreen may warn. Use only documents you trust and keep backups.

## Approval and audit log

Tools that change state (open an app, open a website, send a keyboard shortcut, edit an Excel cell) work in two steps:
JARVIS first shows a preview, and only after you click **Yes** does it run the action using a one-time approval token.
A token works only for the exact action it was issued for, expires after 120 seconds, and can be used once; changing
the app, URL, shortcut, cell value, or modifying the workbook after the preview invalidates it.

Every preview, approval, denial, execution and failure is appended to `~/.jarvis/audit.jsonl`
(set `JARVIS_AUDIT_FILE` to change the path; the file rotates to `audit.jsonl.1` at about 1 MB).
The log records sizes and hashes, not the text you typed into cells. Review it with any text editor.
