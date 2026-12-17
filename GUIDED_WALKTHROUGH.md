# MediaIQ paced walkthrough

This opens the project files one by one in VS Code and pauses for you at each stop. You choose when the screen moves on; it does not auto-run code or make edits.

## Start it

1. Open the MediaIQ folder in VS Code.
2. Open **Terminal → New Terminal**. The terminal must be at the project root (the folder containing `generate_data.py`).
3. Run:

   ```powershell
   .\guided_walkthrough.ps1
   ```

4. Read the short explanation, then press **Enter** to open the next file. Type **Q** to stop. If PowerShell blocks the script, use:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\guided_walkthrough.ps1
   ```

The `code` command must be available in PATH. If it is not, use VS Code's Command Palette and run **Shell Command: Install 'code' command in PATH**, then open a new terminal.

The 25-stop tour covers project setup, source generation, introduced data issues, LLM utilities, inspection/cleaning, the agent decision and joins, outputs, and debugger setup. It also labels unfinished modules as placeholders so you can distinguish implemented behavior from files still to build. A missing file is announced and skipped; for example, run `generate_data.py` before `introduce_issues.py` to create the full input CSVs.

## Watch the agent execute

The walkthrough is for reading files. To observe live code execution instead, open **Run and Debug** with **Ctrl+Shift+D**, select **MediaIQ: Debug Data Agent**, and press **F5**. Set a breakpoint by clicking beside a line number in `agents/data_agent.py`; when it pauses, use **F10** to step over, **F11** to step into, and **F5** to continue. Output appears in the integrated terminal.
