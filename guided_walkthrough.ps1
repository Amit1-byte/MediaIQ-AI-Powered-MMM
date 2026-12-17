$ErrorActionPreference = "Stop"
$projectRoot = $PSScriptRoot
$codeCommand = Get-Command code -ErrorAction SilentlyContinue

if (-not $codeCommand) {
    Write-Error "VS Code's 'code' command was not found. In VS Code, run 'Shell Command: Install code command in PATH', then reopen the terminal."
    exit 1
}

$steps = @(
    @{ Path = "requirements.txt"; Line = 1; Note = "Project dependencies. Install these in the selected .venv before running the project." },
    @{ Path = ".gitignore"; Line = 1; Note = "Files and environment folders Git should ignore." },
    @{ Path = "generate_data.py"; Line = 1; Note = "Creates sales.csv, media.csv, and promotions.csv under data/raw. Run this before the issue injector when rebuilding sample data." },
    @{ Path = "introduce_issues.py"; Line = 1; Note = "Reads media.csv and writes media_challenged.csv with inconsistent channels, a duplicate, negative spend, and missing impressions." },
    @{ Path = "data/raw/sales.csv"; Line = 1; Note = "Untouched sales input; it appears after running generate_data.py." },
    @{ Path = "data/raw/media.csv"; Line = 1; Note = "Original channel-level media data; it appears after running generate_data.py." },
    @{ Path = "data/raw/promotions.csv"; Line = 1; Note = "Promotion and discount data joined into the final dataset." },
    @{ Path = "data/raw/media_challenged.csv"; Line = 1; Note = "Intentionally damaged media input that the agent inspects and cleans." },
    @{ Path = "core/llm.py"; Line = 1; Note = "Shared Ollama interface using qwen2.5:1.5b with text and JSON chat helpers." },
    @{ Path = "test_llm.py"; Line = 1; Note = "Small manual example that asks the local model to explain adstock." },
    @{ Path = "core/data_quality.py"; Line = 1; Note = "CSV inspection, channel standardization, validation, duplicate handling, and negative-spend quarantine." },
    @{ Path = "agents/data_agent.py"; Line = 1; Note = "Agent imports and required analytical schema." },
    @{ Path = "agents/data_agent.py"; Line = 10; Note = "The LLM proposes JSON field mappings; the code checks required targets and valid, distinct source fields." },
    @{ Path = "agents/data_agent.py"; Line = 53; Note = "Agent workflow: inspect, decide mappings, explain risks, clean, aggregate, and join." },
    @{ Path = "agents/data_agent.py"; Line = 146; Note = "Writes the analytical CSV and separate quarantine report." },
    @{ Path = "data/processed/analytical_dataset.csv"; Line = 1; Note = "Final joined dataset for analysis. Rerun the agent after changing inputs or code to refresh it." },
    @{ Path = "data/reports/quarantined_records.csv"; Line = 1; Note = "Negative-spend rows retained for review instead of being used in the analysis output." },
    @{ Path = "app.py"; Line = 1; Note = "Current app entry point; it is empty, so a Streamlit dashboard has not been implemented yet." },
    @{ Path = "README.md"; Line = 1; Note = "Project documentation; currently a placeholder." },
    @{ Path = "core/mmm.py"; Line = 1; Note = "Media-mix modeling module; currently a placeholder." },
    @{ Path = "core/roi.py"; Line = 1; Note = "ROI analysis module; currently a placeholder." },
    @{ Path = "core/optimizer.py"; Line = 1; Note = "Budget optimization module; currently a placeholder." },
    @{ Path = "agents/model_agent.py"; Line = 1; Note = "Model-agent module; currently a placeholder." },
    @{ Path = "agents/insight_agent.py"; Line = 1; Note = "Insight-agent module; currently a placeholder." },
    @{ Path = ".vscode/launch.json"; Line = 1; Note = "VS Code F5 configuration to run agents.data_agent from the project root." }
)

Write-Host "MediaIQ paced project walkthrough" -ForegroundColor Cyan
Write-Host "Each Enter opens the next file or folder in this VS Code window. Read at your pace; type Q to stop."
Write-Host "This tour only navigates files. It does not execute or modify the project."
Write-Host ""

$stepNumber = 0
foreach ($step in $steps) {
    $stepNumber++
    $targetPath = Join-Path $projectRoot $step.Path
    Write-Host "$stepNumber/$($steps.Count) - $($step.Path)" -ForegroundColor Yellow
    Write-Host $step.Note

    if (Test-Path $targetPath) {
        $answer = Read-Host "Press Enter to open $($step.Path) at line $($step.Line), or Q to quit"
        if ($answer -match "^q$") { break }
        & $codeCommand.Source --reuse-window --goto "${targetPath}:$($step.Line)"
    } else {
        Write-Host "Not present yet: $($step.Path). It will appear after the required generation/run step." -ForegroundColor DarkYellow
        $answer = Read-Host "Press Enter for the next tour stop, or Q to quit"
        if ($answer -match "^q$") { break }
    }

    Write-Host ""
}

Write-Host "Walkthrough finished. Use F5 with 'MediaIQ: Debug Data Agent' for a live, breakpoint-controlled run." -ForegroundColor Green
