param([switch]$WeightsOnly)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$env:UV_HTTP_TIMEOUT='600'
$py='.local/train/Scripts/python.exe'
if (!$WeightsOnly) {
if (!(Test-Path $py)) { uv venv --python 3.12 .local/train }
uv pip install --python $py torch==2.7.1+cu126 --index https://download.pytorch.org/whl/cu126
if($LASTEXITCODE){throw 'PyTorch installation failed'}
uv pip install --python $py transformers==4.55.4 peft==0.17.1
if($LASTEXITCODE){throw 'Training dependencies failed'}
}
. .\setup.ps1 -Models q05
New-Item -ItemType Directory -Force .local/student | Out-Null
$base='https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/resolve/7ae557604adf67be50417f59c2c2f167def9a775'
Get-VerifiedAsset "$base/model.safetensors" ".local/student/model.safetensors" "fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe"
foreach ($name in 'config.json','tokenizer_config.json','tokenizer.json','generation_config.json') {
    curl.exe --fail --silent --show-error --location --retry 2 --output ".local/student/$name" "$base/$name"
    if ($LASTEXITCODE) { throw "Could not fetch $name" }
}
