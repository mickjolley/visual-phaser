$ErrorActionPreference = 'Stop'

# PyInstaller writes progress lines to stderr; do not treat native stderr as terminating.
if ($null -ne (Get-Variable -Name PSNativeCommandUseErrorActionPreference -ErrorAction SilentlyContinue)) {
    $PSNativeCommandUseErrorActionPreference = $false
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$parentDir = Split-Path -Parent $scriptDir

if (Test-Path (Join-Path $scriptDir 'VP_Config_GUI.py')) {
    $repoRoot = $scriptDir
} elseif (Test-Path (Join-Path $parentDir 'VP_Config_GUI.py')) {
    $repoRoot = $parentDir
} else {
    throw "Could not locate project root containing VP_Config_GUI.py"
}

$releaseDir = $scriptDir

Set-Location $repoRoot

$pythonExe = 'c:/Users/rjs/AppData/Local/Programs/Python/Python312/python.exe'
$guiBuildDir = Join-Path $releaseDir 'build_gui'
$processorBuildDir = Join-Path $releaseDir 'build_processor'
$appDir = Join-Path $releaseDir 'VP_Config_GUI'
$localIconPath = Join-Path $scriptDir 'branding/VP_Config_GUI.ico'
$repoIconPath = Join-Path $repoRoot 'assets/VP_Config_GUI.ico'
$iconPath = if (Test-Path $localIconPath) { $localIconPath } else { $repoIconPath }
$processorScript = Join-Path $repoRoot 'Visual_Phaser.V1.3.2.py'
if (-not (Test-Path $processorScript)) {
    throw "Processor script not found: $processorScript"
}

if (-not (Test-Path $pythonExe)) {
    throw "Python executable not found: $pythonExe"
}

if (-not (Test-Path $releaseDir)) {
    New-Item -ItemType Directory -Path $releaseDir | Out-Null
}

if (Test-Path $appDir) {
    $existingApp = Get-Item -Path $appDir -Force
    if ($existingApp.PSIsContainer) {
        Remove-Item -Path $appDir -Recurse -Force
    } else {
        Remove-Item -Path $appDir -Force
    }
}

if (Test-Path (Join-Path $releaseDir 'VP_Config_GUI.exe')) {
    Remove-Item -Path (Join-Path $releaseDir 'VP_Config_GUI.exe') -Force
}

$guiArgs = @(
    '-m', 'PyInstaller',
    '--noconfirm',
    '--clean',
    '--windowed',
    '--name', 'VP_Config_GUI',
    '--distpath', $releaseDir,
    '--workpath', $guiBuildDir,
    '--specpath', $releaseDir,
    '--copy-metadata', 'setuptools',
    '--exclude-module', 'torch',
    '--exclude-module', 'tensorflow',
    '--exclude-module', 'onnx',
    (Join-Path $repoRoot 'VP_Config_GUI.py')
)
if (Test-Path $iconPath) {
    $guiArgs += @('--icon', $iconPath)
}
$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $pythonExe @guiArgs
$ErrorActionPreference = $prevErrorAction
$guiExit = $LASTEXITCODE
if ($guiExit -ne 0) {
    throw "GUI build failed with exit code $guiExit"
}

 $prevErrorAction = $ErrorActionPreference
 $ErrorActionPreference = 'Continue'
& $pythonExe -m PyInstaller `
    --noconfirm `
    --clean `
    --onedir `
    --console `
    --name Visual_Phaser.V1.3.2 `
    --distpath $appDir `
    --workpath $processorBuildDir `
    --specpath $releaseDir `
    --copy-metadata setuptools `
    --exclude-module torch `
    --exclude-module tensorflow `
    --exclude-module onnx `
    $processorScript
$ErrorActionPreference = $prevErrorAction

$processorExit = $LASTEXITCODE
if ($processorExit -ne 0) {
    throw "Processor build failed with exit code $processorExit"
}

# Flatten processor output so release layout keeps Visual_Phaser.V1.3.2.exe and
# one shared _internal folder directly under VP_Config_GUI.
$processorDistDir = Join-Path $appDir 'Visual_Phaser.V1.3.2'
if (Test-Path $processorDistDir) {
    $processorInternal = Join-Path $processorDistDir '_internal'
    $appInternal = Join-Path $appDir '_internal'

    if (Test-Path $processorInternal) {
        if (-not (Test-Path $appInternal)) {
            New-Item -ItemType Directory -Path $appInternal | Out-Null
        }

        # Preserve GUI runtime by adding only missing processor files.
        Get-ChildItem -Path $processorInternal -Recurse -File | ForEach-Object {
            $relativePath = $_.FullName.Substring($processorInternal.Length) -replace '^[\\/]+', ''
            $targetPath = Join-Path $appInternal $relativePath
            $targetDir = Split-Path -Parent $targetPath
            if (-not (Test-Path $targetDir)) {
                New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
            }
            if (-not (Test-Path $targetPath)) {
                Copy-Item -Path $_.FullName -Destination $targetPath
            }
        }
    }

    Get-ChildItem -Path $processorDistDir -Force |
        Where-Object { $_.Name -ne '_internal' } |
        ForEach-Object {
            Move-Item -Path $_.FullName -Destination (Join-Path $appDir $_.Name) -Force
        }

    Remove-Item -Path $processorDistDir -Recurse -Force
}

$filesToCopy = @(
    'VP_CONFIG_GUI_QUICKSTART.txt',
    'VP_Config_GUI_README.html',
    'VP_Config_GUI_README.md',
    'VP_Config_GUI_RELEASE.txt'
)

foreach ($file in $filesToCopy) {
    $sourcePath = Join-Path $repoRoot $file
    if (-not (Test-Path $sourcePath)) {
        continue
    }
    Copy-Item -Path $sourcePath -Destination (Join-Path $appDir $file) -Force
}

& $pythonExe (Join-Path $repoRoot 'tools/stage_release_config.py') --output-dir $releaseDir --output-dir $appDir
if ($LASTEXITCODE -ne 0) {
    throw "Release configuration staging failed"
}

$requiredDistConfig = Join-Path $appDir 'VP_configV1.py'
if (-not (Test-Path $requiredDistConfig)) {
    throw "Required distribution file was not copied: $requiredDistConfig"
}

# Copy LICENSE.txt as LICENSE (repo uses .txt extension)
$licenseSource = Join-Path $repoRoot 'LICENSE.txt'
if (Test-Path $licenseSource) {
    Copy-Item -Path $licenseSource -Destination (Join-Path $appDir 'LICENSE') -Force
}

# Ensure setuptools jaraco text resource exists for pkg_resources runtime hook.
$loremPath = Join-Path $appDir '_internal\setuptools\_vendor\jaraco\text\Lorem ipsum.txt'
$loremSource = Join-Path $pythonExe '..\Lib\site-packages\setuptools\_vendor\jaraco\text\Lorem ipsum.txt'
if (-not (Test-Path $loremPath) -and (Test-Path $loremSource)) {
    $loremDir = Split-Path -Parent $loremPath
    if (-not (Test-Path $loremDir)) {
        New-Item -ItemType Directory -Path $loremDir -Force | Out-Null
    }
    Copy-Item -Path $loremSource -Destination $loremPath -Force
}

Write-Host "Build completed successfully. Release is in: $appDir"

# Copy branding PNG from assets
$pngSource = Join-Path $repoRoot 'assets\VP_Config_GUI.png'
if (Test-Path $pngSource) {
    Copy-Item -Path $pngSource -Destination $appDir -Force
}

$minmapSource = Join-Path $repoRoot 'minmap'
$minmapDestination = Join-Path $appDir 'minmap'
if (Test-Path $minmapDestination) {
    Remove-Item -Path $minmapDestination -Recurse -Force
}
Copy-Item -Path $minmapSource -Destination $minmapDestination -Recurse -Force

if (Test-Path $iconPath) {
    Copy-Item -Path $iconPath -Destination $appDir -Force
}

Write-Host "Release package ready in: $appDir"
