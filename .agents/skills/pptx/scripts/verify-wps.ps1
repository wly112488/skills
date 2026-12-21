param(
    [string]$Deck,
    [string]$PreviewRoot = [IO.Path]::GetTempPath(),
    [string]$ExpectedLinksFile,
    [Alias('h')][switch]$Help
)

if ($Help) {
    Write-Output 'Usage: verify-wps.ps1 -Deck <Windows .pptx path> [-PreviewRoot <existing folder>] [-ExpectedLinksFile <UTF-8 file>]'
    Write-Output 'Requires WPS Presentation on Windows. Exports PNG previews and reports editable text shapes and WPS-recognized link addresses as JSON.'
    Write-Output 'List one expected address per line, repeating it once for each expected clickable text. Blank lines are ignored.'
    exit 0
}

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$document = $null
$copy = $null

function Copy-DeckForWps([string]$SourcePath, [string]$CopyPath) {
    $inputStream = [IO.File]::Open($SourcePath, 'Open', 'Read', 'ReadWrite')
    $outputStream = $null
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $originalHash = [BitConverter]::ToString($sha.ComputeHash($inputStream))
        $inputStream.Position = 0
        $outputStream = [IO.File]::Open($CopyPath, 'CreateNew', 'ReadWrite', 'None')
        $inputStream.CopyTo($outputStream)
        $outputStream.Position = 0
        $copyHash = [BitConverter]::ToString($sha.ComputeHash($outputStream))
        if ($copyHash -ne $originalHash) { throw 'Deck changed while copying. Rerun after saving the final file.' }
        $copyHash.Replace('-', '').ToLowerInvariant()
    } finally {
        if ($outputStream) { $outputStream.Dispose() }
        $inputStream.Dispose()
        $sha.Dispose()
    }
}

try {
    if (-not $Deck) { throw 'Provide -Deck or use -Help.' }
    $source = Get-Item -LiteralPath $Deck
    if ($source.PSIsContainer -or $source.Extension -ne '.pptx') { throw 'Deck must be a .pptx file.' }

    $expected = @()
    if ($ExpectedLinksFile) {
        $expected = @(Get-Content -LiteralPath $ExpectedLinksFile -Encoding UTF8 | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        if ($expected.Count -eq 0) { throw 'The expected links file contains no addresses.' }
    }

    $type = [type]::GetTypeFromProgID('KWPP.Application')
    if (-not $type) { throw 'WPS Presentation is not registered as KWPP.Application.' }

    $root = Get-Item -LiteralPath $PreviewRoot
    if (-not $root.PSIsContainer) { throw 'PreviewRoot must be a directory.' }
    $previewDir = Join-Path $root.FullName ('wps-pptx-' + [guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($previewDir)
    $copy = Join-Path $previewDir 'deck.pptx'
    $hash = Copy-DeckForWps $source.FullName $copy

    $wps = [Activator]::CreateInstance($type)
    $document = $wps.Presentations.Open($copy, -1, 0, 0)
    $slideWidth = [double]$document.PageSetup.SlideWidth
    $slideHeight = [double]$document.PageSetup.SlideHeight
    $scale = 1600 / [Math]::Max($slideWidth, $slideHeight)
    $width = [int][Math]::Round($slideWidth * $scale)
    $height = [int][Math]::Round($slideHeight * $scale)
    $pages = @(
        for ($n = 1; $n -le $document.Slides.Count; $n++) {
            $slide = $document.Slides.Item($n)
            $preview = Join-Path $previewDir ('slide-{0:D2}.png' -f $n)
            $slide.Export($preview, 'PNG', $width, $height)
            if (-not (Test-Path -LiteralPath $preview -PathType Leaf)) { throw "WPS did not export slide $n." }

            $addresses = @(
                for ($i = 1; $i -le $slide.Hyperlinks.Count; $i++) {
                    $address = $slide.Hyperlinks.Item($i).Address
                    if ($address) { $address }
                }
            )
            $textShapes = 0
            for ($i = 1; $i -le $slide.Shapes.Count; $i++) {
                $shape = $slide.Shapes.Item($i)
                if ($shape.HasTextFrame -and $shape.TextFrame.HasText) { $textShapes++ }
            }
            [pscustomobject]@{ slide = $n; preview = $preview; textShapes = $textShapes; externalLinks = $addresses }
        }
    )

    $found = @($pages | ForEach-Object { $_.externalLinks })
    $missing = @(
        foreach ($link in ($expected | Group-Object -CaseSensitive)) {
            $count = @($found | Where-Object { $_ -ceq $link.Name }).Count
            if ($count -lt $link.Count) {
                [pscustomobject]@{ address = $link.Name; expected = $link.Count; found = $count }
            }
        }
    )

    [pscustomobject]@{
        deck = $source.FullName
        sha256 = $hash
        previewDirectory = $previewDir
        slides = $pages
        missingLinks = $missing
    } | ConvertTo-Json -Depth 5

    if ($missing.Count) { throw 'WPS did not recognize all expected links. See missingLinks in the JSON report.' }
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
} finally {
    try {
        if ($document) { $document.Close() }
    } finally {
        if ($copy -and [IO.File]::Exists($copy)) { [IO.File]::Delete($copy) }
    }
}
