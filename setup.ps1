param([string[]]$Models = @("q05"))
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force .local | Out-Null
function Get-VerifiedAsset($Url,$Path,$Digest) {
    if (!(Test-Path -LiteralPath $Path)) {
        for ($attempt=0; $attempt -lt 3; $attempt++) {
            curl.exe --fail --silent --show-error --location --continue-at - --output "$Path.part" $Url
            if ($LASTEXITCODE -eq 0) { break }
        }
        if ($LASTEXITCODE -ne 0) { throw "Download failed $Path" }
        if ((Get-FileHash "$Path.part").Hash -ne $Digest) { throw "Invalid digest $Path" }
        Move-Item -LiteralPath "$Path.part" -Destination $Path
    }
    if ((Get-FileHash $Path).Hash -ne $Digest) { throw "Invalid digest $Path" }
}
Get-VerifiedAsset 'https://github.com/ggml-org/llama.cpp/releases/download/b13852/llama-b13852-bin-win-vulkan-x64.zip' '.local/runtime.zip' 'be9ab01bd55391629e8632b16af314a043e6b228c8ede02118f3bea07b31cdf9'
if (!(Test-Path .local/runtime/llama-server.exe)) { Expand-Archive .local/runtime.zip .local/runtime -Force }
$catalog = Get-Content models.json -Raw | ConvertFrom-Json
foreach ($model in $Models) {
    $entry = $catalog.$model
    if (!$entry) { throw "Unknown model $model" }
    Get-VerifiedAsset "https://huggingface.co/$($entry[2])" ".local/$($entry[0])" $entry[1]
    Write-Output "Verified $model"
}
Write-Output 'Verified runtime archive and model.'
