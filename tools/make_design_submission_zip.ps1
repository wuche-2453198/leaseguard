param(
    [string]$OutDir = "DESIGN\deliverables",
    [string]$DeliverablesDir = "DESIGN\deliverables"
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$OutPath = [System.IO.Path]::GetFullPath((Join-Path $Root $OutDir))
$DeliverablesPath = [System.IO.Path]::GetFullPath((Join-Path $Root $DeliverablesDir))
$Stage = Join-Path $Root (".local\submission-stage-" + [guid]::NewGuid().ToString("N"))
$Documents = @(
    "LeaseGuard-Design-v1.0.pdf",
    "LeaseGuard-Design-v1.0.docx",
    "LeaseGuard-Design-Models-v1.0.pdf",
    "LeaseGuard-Design-Models-v1.0.docx"
)
$Reports = @(
    "DESIGN\review\build-report.md",
    "DESIGN\review\models-pack-report.md",
    "DESIGN\review\check-report.md",
    "DESIGN\review\leaseline-validation-2026-11-19.md"
)

[System.IO.Directory]::CreateDirectory($OutPath) | Out-Null
[System.IO.Directory]::CreateDirectory($Stage) | Out-Null

function Copy-Relative([string]$RelativePath) {
    $source = Join-Path $Root $RelativePath
    if (-not (Test-Path -LiteralPath $source)) {
        throw "Missing submission source: $source"
    }
    $target = Join-Path $Stage $RelativePath
    [System.IO.Directory]::CreateDirectory((Split-Path $target -Parent)) | Out-Null
    Copy-Item -LiteralPath $source -Destination $target -Recurse -Force
}

try {
    foreach ($name in $Documents) {
        Copy-Item -LiteralPath (Join-Path $DeliverablesPath $name) -Destination (Join-Path $Stage $name) -Force
    }

    foreach ($path in @(
        "DESIGN\src\sections",
        "DESIGN\src\detail\03-models.md",
        "DESIGN\models",
        "DESIGN\ui",
        "tools\build_design.py",
        "tools\build_models_pack.py",
        "tools\check_design.py",
        "tools\make_design_submission_zip.sh",
        "tools\make_design_submission_zip.ps1",
        "tools\md2docx.py",
        "tools\docx_to_pdf.ps1",
        "tools\design-fontconfig.conf",
        "tools\render_puml.sh",
        "tools\render_html.sh",
        "tools\vendor\plantuml.jar",
        "tools\DESIGN-REPRODUCE.md"
    )) {
        Copy-Relative $path
    }
    foreach ($path in $Reports) {
        Copy-Relative $path
    }

    $noteSource = Get-ChildItem -LiteralPath $DeliverablesPath -File -Filter "*.txt" | Select-Object -First 1
    if ($null -eq $noteSource) {
        throw "Missing submission note text file."
    }
    Copy-Item -LiteralPath $noteSource.FullName -Destination (Join-Path $Stage $noteSource.Name) -Force

    $zipPath = Join-Path $Stage "LeaseGuard-Design-sources-v1.0.zip"
    Compress-Archive -Path (Join-Path $Stage "*") -DestinationPath $zipPath -CompressionLevel Optimal -Force

    foreach ($name in $Documents + "LeaseGuard-Design-sources-v1.0.zip" + $noteSource.Name) {
        Move-Item -LiteralPath (Join-Path $Stage $name) -Destination (Join-Path $OutPath $name) -Force
    }
}
finally {
    if (Test-Path -LiteralPath $Stage) {
        $resolvedStage = (Resolve-Path -LiteralPath $Stage).Path
        $resolvedRoot = (Resolve-Path -LiteralPath $Root).Path
        if ($resolvedStage.StartsWith($resolvedRoot + [System.IO.Path]::DirectorySeparatorChar)) {
            Remove-Item -LiteralPath $resolvedStage -Recurse -Force
        }
    }
}
