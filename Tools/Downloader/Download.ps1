param([ValidateSet('Menu','Main','Extra','All','Check')][string]$Mode='Menu',[string]$Root=$PSScriptRoot)
$ErrorActionPreference='Stop'
# Decimal MB, with headroom below the requested 512 MB upload ceiling.
$MaxClipBytes=500000000
function Seconds($stamp){
    if($stamp -notmatch '^\d{2}:[0-5]\d:[0-5]\d$'){throw "Invalid timestamp: $stamp"}
    $h,$m,$s=$stamp.Split(':')
    return (3600*[int]$h+60*[int]$m+[int]$s)
}
function TestClip($path,$length,[switch]$IgnoreSize){
    if(!(Test-Path -LiteralPath $path -PathType Leaf)){return $false}
    if(!$IgnoreSize -and (Get-Item -LiteralPath $path).Length -gt $MaxClipBytes){return $false}
    $raw= & ffprobe -v error -show_streams -show_format -of json $path
    if($LASTEXITCODE){return $false}
    $meta=$raw | ConvertFrom-Json
    $v=@($meta.streams | Where-Object codec_type -eq video)
    $a=@($meta.streams | Where-Object codec_type -eq audio)
    return ($v.Count -eq 1 -and $v[0].width -eq 1920 -and $v[0].height -eq 1080 -and !$a.Count -and [double]$meta.format.duration -gt 0 -and [math]::Abs([double]$meta.format.duration-$length) -le 3)
}
$list=Join-Path $Root 'Sources.csv'
if(!(Test-Path -LiteralPath $list)){throw 'Copy Sources_Template.csv to Sources.csv and fill in the clip list first.'}
$rows=@(Import-Csv -LiteralPath $list -Encoding UTF8)
if(!$rows.Count){throw 'Empty clip list.'}
$names=@{}
foreach($r in $rows){
    $n=$r.Filename
    if($r.Group -notin 'Main','Extra' -or [string]::IsNullOrWhiteSpace($r.Creator)){throw "Missing creator or invalid group: $n"}
    if($r.URL -cnotmatch '^https://(?:(?:www\.)?youtube\.com/watch\?v=|youtu\.be/)[A-Za-z0-9_-]{11}$' -or $r.URL -match 'REPLACE_ME'){throw "Use a clean YouTube video URL for $n"}
    if($n -notmatch '^[a-z0-9][a-z0-9_-]{0,95}$' -or $n -match '^(con|prn|aux|nul|com\d|lpt\d)$' -or $names[$n]){throw "Unsafe or duplicate filename: $n"}
    $names[$n]=$true
    if((Seconds $r.End) -le (Seconds $r.Start)){throw "End must follow start: $n"}
}
if($Mode -eq 'Check'){Write-Host "Validated $($rows.Count) clips."; exit 0}
if($Mode -eq 'Menu'){
    $choice=Read-Host '1 Main clips / 2 Extras / 3 One source / 4 All'
    switch($choice){
        '1' {$Mode='Main'}
        '2' {$Mode='Extra'}
        '3' {
            $urls=@($rows.URL | Select-Object -Unique)
            for($i=0;$i -lt $urls.Count;$i++){Write-Host "$($i+1) $($urls[$i])"}
            $pick=[int](Read-Host 'Source number')
            if($pick -lt 1 -or $pick -gt $urls.Count){throw 'Invalid source'}
            $rows=@($rows | Where-Object URL -CEQ $urls[$pick-1])
            $Mode='All'
        }
        '4' {$Mode='All'}
        default {throw 'Invalid option'}
    }
}
if($Mode -ne 'All'){$rows=@($rows | Where-Object Group -eq $Mode)}
if(!$rows.Count){throw 'No matching clips.'}
foreach($tool in 'yt-dlp','ffmpeg','ffprobe','deno'){if(!(Get-Command $tool -ErrorAction SilentlyContinue)){throw "Missing $tool. See README.md."}}
$failed=0
foreach($r in $rows){
    $temp=$null
    try{
        $folder=if($r.Group -eq 'Main'){'Gameplay_HQ_1080p'}else{'Extras_HQ_1080p'}
        $dir=Join-Path $Root $folder
        [IO.Directory]::CreateDirectory($dir) | Out-Null
        $out=Join-Path $dir ($r.Filename+'.mp4')
        $length=(Seconds $r.End)-(Seconds $r.Start)
        if(Test-Path -LiteralPath $out){
            if(TestClip $out $length){Write-Host "Skipping verified $out";continue}
            throw 'Existing file failed verification. Move it aside and retry.'
        }
        $temp=Join-Path $dir ([guid]::NewGuid().ToString())
        [IO.Directory]::CreateDirectory($temp) | Out-Null
        $target=Join-Path $temp 'clip.%(ext)s'
        Write-Host "$($r.Creator) - $($r.Filename)"
        & yt-dlp --ignore-config --no-playlist --js-runtimes deno -f 'bv[width=1920][height=1080]' -S 'fps,br' --downloader ffmpeg --download-sections "*$($r.Start)-$($r.End)" --remux-video mp4 -o $target -- $r.URL
        if($LASTEXITCODE){throw "yt-dlp failed ($LASTEXITCODE)"}
        $clip=Join-Path $temp 'clip.mp4'
        if(!(TestClip $clip $length -IgnoreSize)){throw 'Section extraction failed: wrong dimensions, audio or duration. No full-video fallback.'}
        if((Get-Item -LiteralPath $clip).Length -gt $MaxClipBytes){
            # Preserve native FPS and resolution; reduce bitrate only when needed.
            $bounded=Join-Path $temp 'bounded.mp4'
            $kbps=[math]::Floor(0.94*$MaxClipBytes*8/(1000*($length+3)))
            for($attempt=0;$attempt -lt 3;$attempt++){
                $rate="${kbps}k"
                & ffmpeg -hide_banner -loglevel error -y -i $clip -map 0:v:0 -an -c:v libx264 -preset medium -b:v $rate -maxrate $rate -bufsize "$(2*$kbps)k" -pix_fmt yuv420p -movflags +faststart $bounded
                if($LASTEXITCODE){throw 'Size-limited encoding failed.'}
                if(TestClip $bounded $length){break}
                $kbps=[math]::Floor($kbps*0.75)
            }
            $clip=$bounded
        }
        if(!(TestClip $clip $length)){throw 'Final clip failed size, dimensions, audio or duration verification.'}
        [IO.File]::Move($clip,$out)
        Write-Host "Verified $out"
    }catch{
        $failed++
        $msg="$(Get-Date -Format s) $($r.Filename) $($r.URL) $_"
        Write-Warning $msg
        Add-Content -LiteralPath (Join-Path $Root 'failed_HQ.txt') -Value $msg -Encoding UTF8
    }finally{
        if($temp -and (Test-Path -LiteralPath $temp)){Remove-Item -LiteralPath $temp -Recurse -Force}
    }
}
if($failed){throw "$failed clip(s) failed. See failed_HQ.txt."}
Write-Host 'Done. Check clip boundaries before editing.'
