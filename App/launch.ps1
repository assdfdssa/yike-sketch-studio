param([switch]$NoBrowser,[switch]$Stop)
$ErrorActionPreference='Stop'
$projectPath=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$statePath=Join-Path $PSScriptRoot '.runtime\server.json'
function Get-LocalSession {
    if(Test-Path -LiteralPath $statePath){
        try {
            $info=Get-Content -Raw -LiteralPath $statePath -Encoding UTF8 | ConvertFrom-Json
            if($info.url -notmatch '^http://127\.0\.0\.1:\d+$'){return $null}
            $check=Invoke-RestMethod -Uri ($info.url+'/api/status') -TimeoutSec 2
            if($check.app -eq 'sketch-studio' -and $check.project_root -eq $projectPath){return $info}
        } catch {}
    }
    return $null
}
try {
    $sessionInfo=Get-LocalSession
    if($Stop){
        if($sessionInfo){
            $library=Invoke-RestMethod -Uri ($sessionInfo.url+'/api/library') -TimeoutSec 10
            Invoke-RestMethod -Method Post -Uri ($sessionInfo.url+'/api/stop') -ContentType 'application/json' -Headers @{'Origin'=$sessionInfo.url;'X-Sketch-Token'=$library.token} -Body '{}' | Out-Null
        }
        exit 0
    }
    if(-not $sessionInfo){
        $candidates=@()
        $commands=Get-Command python.exe -All -ErrorAction SilentlyContinue
        foreach($command in $commands){if($command.Source -notlike '*WindowsApps*'){$candidates+=$command.Source}}
        $candidates+=(Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe')
        $pythonPath=$candidates | Where-Object {Test-Path -LiteralPath $_} | Select-Object -First 1
        if(-not $pythonPath){throw '未找到 Python。可先安装 Python 3，或直接打开 App\一刻速写.html 进行绘画练习。'}
        $runtimePath=Join-Path $PSScriptRoot '.runtime'
        New-Item -ItemType Directory -Path $runtimePath -Force | Out-Null
        $serverPath=Join-Path $PSScriptRoot 'local_server.py'
        Start-Process -FilePath $pythonPath -ArgumentList @('-B','-u',('"'+$serverPath+'"')) -WorkingDirectory $projectPath -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtimePath 'server.log') -RedirectStandardError (Join-Path $runtimePath 'server-error.log') | Out-Null
        for($attempt=0;$attempt -lt 60;$attempt++){
            Start-Sleep -Milliseconds 200
            $sessionInfo=Get-LocalSession
            if($sessionInfo){break}
        }
        if(-not $sessionInfo){throw '本地服务未启动，请查看 App\.runtime\server-error.log。'}
    }
    if(-not $NoBrowser){Start-Process ($sessionInfo.url+'/App/index.html')}
    else {Write-Output ($sessionInfo.url+'/App/index.html')}
} catch {
    if($NoBrowser){Write-Error $_;exit 1}
    Add-Type -AssemblyName PresentationFramework
    [System.Windows.MessageBox]::Show($_.Exception.Message,'一刻速写启动提示') | Out-Null
    exit 1
}
