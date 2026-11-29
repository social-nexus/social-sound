<#
  Social Nexus - Gerenciador da biblioteca de modelos

  ARQUIVO COMPARTILHADO: deve ser IDENTICO em social-sound e social-music-beat.
  Especificacao: docs/ARMAZENAMENTO.md. Ao alterar, suba $StorageManagerVersion
  e copie este arquivo sem mudancas para o outro repositorio.

  Parametros:
    -Root <pasta>       usa esta raiz (sem perguntar a pasta)
    -App <nome>         social-sound | social-music-beat (quem esta chamando)
    -NonInteractive     nao faz perguntas (testes e chamadas automaticas)
    -RemoveOriginals    no modo nao interativo, apaga as origens ja verificadas
  Saida: 0 concluido, 1 erro (originais preservados), 2 cancelado pela pessoa.
#>
param(
    [string]$Root,
    [ValidateSet("social-sound", "social-music-beat")]
    [string]$App = "social-sound",
    [switch]$NonInteractive,
    [switch]$RemoveOriginals
)

$StorageManagerVersion = "2.2.0"
$ErrorActionPreference = "Stop"

class CancelledByUser : System.Exception {
    CancelledByUser([string]$message) : base($message) {}
}

# ---------------------------------------------------------------- caminhos
function Get-NormalPath([string]$Path) {
    return [IO.Path]::GetFullPath($Path).TrimEnd('\')
}

function Test-IsSameOrChild([string]$Child, [string]$Parent) {
    $c = Get-NormalPath $Child
    $p = Get-NormalPath $Parent
    return $c.Equals($p, [StringComparison]::OrdinalIgnoreCase) -or
           ($c + '\').StartsWith($p + '\', [StringComparison]::OrdinalIgnoreCase)
}

function Get-ConfigDir { return (Join-Path $env:LOCALAPPDATA "SocialNexus") }
function Get-ConfigFile { return (Join-Path (Get-ConfigDir) "model-storage.bat") }

function Read-BatValue([string]$File, [string]$Name) {
    # Le 'set "NOME=valor"' sem executar o arquivo.
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { return $null }
    foreach ($line in [IO.File]::ReadAllLines($File)) {
        $m = [regex]::Match($line, '^\s*set\s+"' + [regex]::Escape($Name) + '=(.*)"\s*$', 'IgnoreCase')
        if ($m.Success -and $m.Groups[1].Value.Trim()) { return $m.Groups[1].Value.Trim() }
    }
    return $null
}

function Assert-SafeRoot([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { throw "Informe uma pasta para a biblioteca de modelos." }
    if ($Path -match '["&|<>^%!;()]') {
        throw "O caminho '$Path' contem caracteres que nao funcionam nos arquivos .bat (`" & | < > ^ % ! ; ( )). Escolha uma pasta sem eles, por exemplo D:\IA_MODELS."
    }
    if (-not [IO.Path]::IsPathRooted($Path)) { throw "Use um caminho completo, por exemplo D:\IA_MODELS." }
    $full = Get-NormalPath $Path
    if ($full -match '^[A-Za-z]:$' -or $full -match '^\\\\[^\\]+\\[^\\]+$') {
        throw "Escolha uma pasta dentro do disco, por exemplo D:\IA_MODELS, e nao apenas a raiz do disco."
    }
    $driveRoot = [IO.Path]::GetPathRoot($full)
    if (-not (Test-Path -LiteralPath $driveRoot)) { throw "A unidade $driveRoot nao esta disponivel." }
    return $full
}

function Get-DefaultRoot {
    $systemDrive = [IO.Path]::GetPathRoot($env:SystemRoot)
    $preferred = $systemDrive
    $fixed = @(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" -ErrorAction SilentlyContinue |
        Where-Object { $_.DeviceID -and $_.FreeSpace -ne $null } |
        Sort-Object -Property FreeSpace -Descending)
    $secondary = $fixed | Where-Object { ($_.DeviceID + '\') -ne $systemDrive -and $_.FreeSpace -gt 15GB } | Select-Object -First 1
    if ($secondary) { $preferred = $secondary.DeviceID + '\' }
    return (Join-Path $preferred "IA_MODELS")
}

function Format-Size([double]$Bytes) {
    if ($Bytes -ge 1GB) { return ("{0:N2} GB" -f ($Bytes / 1GB)) }
    return ("{0:N0} MB" -f [math]::Max(1, [math]::Round($Bytes / 1MB)))
}

# ---------------------------------------------------------------- arvore de arquivos
function Get-TreeFiles([string]$Dir) {
    # Lista arquivos sem seguir links simbolicos/junctions (o PowerShell 5.1 os seguiria).
    $files = New-Object System.Collections.ArrayList
    $hasReparse = $false
    $stack = New-Object System.Collections.Stack
    $stack.Push([IO.DirectoryInfo]::new($Dir))
    while ($stack.Count -gt 0) {
        $current = $stack.Pop()
        foreach ($item in $current.GetFileSystemInfos()) {
            if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                $hasReparse = $true
                continue
            }
            if ($item -is [IO.DirectoryInfo]) { $stack.Push($item) } else { [void]$files.Add($item) }
        }
    }
    return [pscustomobject]@{ Files = $files; HasReparse = $hasReparse }
}

function Get-FileSha256([string]$Path) {
    # .NET direto em vez de Get-FileHash: aberto a partir do PowerShell 7 (ex.: GitHub Actions), o Windows
    # PowerShell 5.1 herda o PSModulePath do 7 e esse comando deixa de existir.
    $sha = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($Path)
    try {
        return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '')
    } finally {
        $stream.Dispose()
        $sha.Dispose()
    }
}

# ---------------------------------------------------------------- plano de migracao
function Get-PersistentEnv([string]$Name) {
    # Valor salvo no Windows (usuario, depois maquina). Ignora o valor do processo, que o config.bat pode ter trocado.
    # Os testes usam SOCIAL_NEXUS_STORAGE_ENV_SCOPE=Process para nunca ler as variaveis reais do computador.
    $scopes = @("User", "Machine")
    if ($env:SOCIAL_NEXUS_STORAGE_ENV_SCOPE -eq "Process") { $scopes = @("Process") }
    foreach ($scope in $scopes) {
        $value = [Environment]::GetEnvironmentVariable($Name, $scope)
        if (-not [string]::IsNullOrWhiteSpace($value)) {
            try { if ([IO.Path]::IsPathRooted($value)) { return $value.Trim().Trim('"') } } catch { }
        }
    }
    return $null
}

function Get-MigrationPlan([string]$NewRoot, [string]$PreviousRoot) {
    $userCache = Join-Path $env:USERPROFILE ".cache"
    $candidates = @(
        @{ Label = "Hugging Face (VoxCPM2, Whisper e outros)"; Source = (Join-Path $userCache "huggingface"); Sub = "HuggingFace"; SystemCache = $true },
        @{ Label = "PyTorch"; Source = (Join-Path $userCache "torch"); Sub = "Torch"; SystemCache = $true },
        @{ Label = "GGUF do Social Sound"; Source = (Join-Path $env:LOCALAPPDATA "SocialSound\models"); Sub = "LLM"; SystemCache = $false },
        @{ Label = "GGUF do Social Music Beat"; Source = (Join-Path $env:LOCALAPPDATA "SocialMusicBeat\models"); Sub = "LLM"; SystemCache = $false },
        @{ Label = "Narradores (Supertonic)"; Source = (Join-Path $env:LOCALAPPDATA "SocialNexus\Models\Narradores"); Sub = "Narradores"; SystemCache = $false },
        # Motor llama.cpp: a mesma versao nas duas ferramentas; fica uma copia so, compartilhada.
        @{ Label = "Motor llama.cpp do Social Sound"; Source = (Join-Path $env:LOCALAPPDATA "SocialSound\runtime"); Sub = "Runtimes\llama.cpp"; SystemCache = $false },
        @{ Label = "Motor llama.cpp do Social Music Beat"; Source = (Join-Path $env:LOCALAPPDATA "SocialMusicBeat\runtime"); Sub = "Runtimes\llama.cpp"; SystemCache = $false }
    )
    # Caches que a pessoa ja tinha movido com variaveis do Windows (ex.: HF_HOME=D:\IA-Cache\huggingface).
    foreach ($var in @(
        @{ Name = "HF_HOME"; Sub = "HuggingFace"; Label = "Hugging Face" },
        @{ Name = "HF_HUB_CACHE"; Sub = "HuggingFace\hub"; Label = "Hugging Face (hub)" },
        @{ Name = "HUGGINGFACE_HUB_CACHE"; Sub = "HuggingFace\hub"; Label = "Hugging Face (hub)" },
        @{ Name = "TORCH_HOME"; Sub = "Torch"; Label = "PyTorch" })) {
        $value = Get-PersistentEnv $var.Name
        if (-not $value) { continue }
        if ($candidates | Where-Object { Test-IsSameOrChild $value $_.Source }) { continue }
        $candidates += @{ Label = "$($var.Label) (variavel $($var.Name) do Windows)"; Source = $value; Sub = $var.Sub; SystemCache = $true }
    }
    if ($PreviousRoot) {
        foreach ($sub in @("HuggingFace", "Torch", "LLM", "Narradores", "Social-Sound", "Runtimes", "SHARED")) {
            $candidates += @{ Label = "Biblioteca anterior: $sub"; Source = (Join-Path $PreviousRoot $sub); Sub = $sub; SystemCache = $false }
        }
    }
    $plan = New-Object System.Collections.ArrayList
    foreach ($c in $candidates) {
        if (-not (Test-Path -LiteralPath $c.Source -PathType Container)) { continue }
        $src = Get-NormalPath $c.Source
        $dst = Get-NormalPath (Join-Path $NewRoot $c.Sub)
        if ($src.Equals($dst, [StringComparison]::OrdinalIgnoreCase)) { continue }
        if (([IO.DirectoryInfo]::new($src).Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            Write-Warning "[$($c.Label)] $src e um link/junction; foi ignorado."
            continue
        }
        if ((Test-IsSameOrChild $dst $src) -or (Test-IsSameOrChild $src $dst)) {
            throw "A pasta escolhida se sobrepoe a $src ($($c.Label)). Escolha outra pasta para a biblioteca."
        }
        $tree = Get-TreeFiles $src
        if ($tree.Files.Count -eq 0) { continue }
        $toCopy = 0
        foreach ($f in $tree.Files) {
            $target = Join-Path $dst $f.FullName.Substring($src.Length).TrimStart('\')
            if (-not (Test-Path -LiteralPath $target)) { $toCopy += $f.Length }
        }
        [void]$plan.Add([pscustomobject]@{
            Label = $c.Label; Source = $src; Destination = $dst; Tree = $tree
            BytesToCopy = $toCopy; SystemCache = $c.SystemCache
            Copied = $false; Conflicts = (New-Object System.Collections.ArrayList)
        })
    }
    return ,$plan
}

function Assert-FreeSpace($Plan, [string]$NewRoot) {
    $needed = ($Plan | Measure-Object -Property BytesToCopy -Sum).Sum
    if (-not $needed) { return }
    $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($NewRoot))
    $margin = 512MB
    if ($drive.AvailableFreeSpace -lt ($needed + $margin)) {
        throw ("Espaco insuficiente em {0}: a copia precisa de {1} e ha {2} livres. Nada foi alterado." -f
            $drive.Name, (Format-Size $needed), (Format-Size $drive.AvailableFreeSpace))
    }
}

function Copy-VerifiedDirectory($Entry) {
    $src = $Entry.Source
    $dst = $Entry.Destination
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    $preexisting = @{}
    foreach ($f in $Entry.Tree.Files) {
        $rel = $f.FullName.Substring($src.Length).TrimStart('\')
        if (Test-Path -LiteralPath (Join-Path $dst $rel)) { $preexisting[$rel] = $true }
    }
    Write-Host ""
    Write-Host "[$($Entry.Label)] Copiando $(Format-Size $Entry.BytesToCopy) de $src"
    Write-Host "    para $dst"
    # /XC /XN /XO: nunca sobrescreve arquivos que ja existem no destino. /XJ: nao segue junctions.
    & robocopy $src $dst /E /COPY:DAT /DCOPY:DAT /R:2 /W:2 /XJ /XC /XN /XO /NFL /NDL /NJH /NJS /NP | Out-Null
    $code = $LASTEXITCODE
    if ($code -ge 8) { throw "Falha na copia de $($Entry.Label) (robocopy $code). Os originais foram preservados." }

    foreach ($f in $Entry.Tree.Files) {
        $rel = $f.FullName.Substring($src.Length).TrimStart('\')
        $target = Join-Path $dst $rel
        if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
            throw "Verificacao falhou em $($Entry.Label): arquivo ausente no destino: $rel. Os originais foram preservados."
        }
        $sameSize = ((Get-Item -LiteralPath $target -Force).Length -eq $f.Length)
        $sameHash = $sameSize -and ((Get-FileSha256 $f.FullName) -eq (Get-FileSha256 $target))
        if ($sameHash) { continue }
        if ($preexisting.ContainsKey($rel)) {
            [void]$Entry.Conflicts.Add($rel)
            continue
        }
        throw "Verificacao SHA-256 falhou em $($Entry.Label): $rel. Os originais foram preservados."
    }
    $Entry.Copied = $true
    if ($Entry.Conflicts.Count -gt 0) {
        Write-Warning "[$($Entry.Label)] $($Entry.Conflicts.Count) arquivo(s) ja existiam no destino com conteudo diferente. A origem sera mantida."
    } else {
        Write-Host "[$($Entry.Label)] Copia verificada."
    }
}

# ---------------------------------------------------------------- ACE-Step (Social Music Beat)
function Get-AceStepDir {
    if ($env:ACESTEP_DIR) { return $env:ACESTEP_DIR }
    $fromFile = Read-BatValue (Join-Path (Get-ConfigDir) "acestep-path.bat") "ACESTEP_DIR"
    if ($fromFile) { return $fromFile }
    return "C:\ACE-Step-1.5"
}

function Get-AceStepCheckpointsDir {
    # Pergunta ao proprio ACE-Step onde ficam os checkpoints (ele nao aceita variavel de ambiente).
    $aceDir = Get-AceStepDir
    if (-not $aceDir -or -not (Test-Path -LiteralPath $aceDir -PathType Container)) { return $null }
    $downloader = Join-Path $aceDir "acestep\model_downloader.py"
    $python = Join-Path $aceDir "python_embeded\python.exe"
    if (-not (Test-Path -LiteralPath $python)) { $python = Join-Path $aceDir "python_embedded\python.exe" }
    if (-not (Test-Path -LiteralPath $downloader) -or -not (Test-Path -LiteralPath $python)) { return $null }
    Push-Location $aceDir
    try {
        $out = & $python -c "import acestep.model_downloader as m; print(m.get_checkpoints_dir())" 2>&1
        $exit = $LASTEXITCODE
    } finally { Pop-Location }
    if ($exit -ne 0 -or -not $out) { return $null }
    $dir = ([string]($out | Select-Object -Last 1)).Trim()
    if ([string]::IsNullOrWhiteSpace($dir)) { return $null }
    return $dir
}

function Get-JunctionTarget([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if (-not $item -or (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)) { return $null }
    $target = [string](@($item.Target)[0])
    if ([string]::IsNullOrWhiteSpace($target)) { throw "$Path e um link, mas o Windows nao informou o destino. Nada foi alterado." }
    return (Get-NormalPath $target)
}

function Remove-JunctionOnly([string]$Path) {
    # rmdir remove so o link; Remove-Item no PowerShell 5.1 poderia apagar o conteudo do destino.
    & cmd.exe /d /c "rmdir `"$Path`"" | Out-Null
    if (Test-Path -LiteralPath $Path) { throw "Nao foi possivel remover a junction $Path." }
}

function New-VerifiedJunction([string]$Path, [string]$Target) {
    New-Item -ItemType Junction -Path $Path -Target $Target -ErrorAction Stop | Out-Null
    if ((Get-JunctionTarget $Path) -ne (Get-NormalPath $Target)) { throw "O Windows nao confirmou a junction $Path -> $Target." }
}

function Install-AceStepJunction([string]$Source, [string]$Destination, $Moved) {
    # Faz os checkpoints do ACE-Step apontarem para <raiz>\ACE-Step.
    $src = Get-NormalPath $Source
    $dst = Get-NormalPath $Destination
    if ((Test-IsSameOrChild $dst $src) -or (Test-IsSameOrChild $src $dst)) {
        throw "A pasta do ACE-Step ($src) se sobrepoe a biblioteca. Escolha outra pasta."
    }
    New-Item -ItemType Directory -Force -Path $dst | Out-Null

    $current = Get-JunctionTarget $src
    if ($current) {
        if ($current.Equals($dst, [StringComparison]::OrdinalIgnoreCase)) {
            Write-Host "[ACE-Step] Junction ja aponta para $dst"
            return
        }
        # Junction para outra pasta (ex.: biblioteca anterior): copia, verifica e redireciona.
        if (Test-Path -LiteralPath $current -PathType Container) {
            $tree = Get-TreeFiles $current
            if ($tree.Files.Count -gt 0) {
                $entry = [pscustomobject]@{ Label = "ACE-Step"; Source = $current; Destination = $dst; Tree = $tree
                    BytesToCopy = ($tree.Files | Measure-Object -Property Length -Sum).Sum; SystemCache = $false
                    Copied = $false; Conflicts = (New-Object System.Collections.ArrayList) }
                Assert-FreeSpace @($entry) $dst
                Copy-VerifiedDirectory $entry
                [void]$Moved.Add($entry)
            }
        }
        Remove-JunctionOnly $src
        try {
            New-VerifiedJunction $src $dst
        } catch {
            if (-not (Test-Path -LiteralPath $src)) { New-Item -ItemType Junction -Path $src -Target $current | Out-Null }
            throw "Nao foi possivel redirecionar a junction do ACE-Step. A anterior foi restaurada. Detalhe: $($_.Exception.Message)"
        }
        Write-Host "[ACE-Step] Junction redirecionada: $src -> $dst"
        return
    }

    if (Test-Path -LiteralPath $src -PathType Container) {
        $tree = Get-TreeFiles $src
        if ($tree.Files.Count -gt 0) {
            $entry = [pscustomobject]@{ Label = "ACE-Step"; Source = $src; Destination = $dst; Tree = $tree
                BytesToCopy = ($tree.Files | Measure-Object -Property Length -Sum).Sum; SystemCache = $false
                Copied = $false; Conflicts = (New-Object System.Collections.ArrayList) }
            Assert-FreeSpace @($entry) $dst
            Copy-VerifiedDirectory $entry
            if ($entry.Conflicts.Count -gt 0) { throw "Conflitos na copia do ACE-Step; nada foi redirecionado." }
        }
        $backup = "$src.backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Move-Item -LiteralPath $src -Destination $backup
        try {
            New-VerifiedJunction $src $dst
        } catch {
            if (Test-Path -LiteralPath $src) { Remove-JunctionOnly $src }
            Move-Item -LiteralPath $backup -Destination $src
            throw "Nao foi possivel criar a junction do ACE-Step. A pasta original foi restaurada. Detalhe: $($_.Exception.Message)"
        }
        Write-Host "[ACE-Step] Junction criada: $src -> $dst"
        Write-Host "[ACE-Step] Backup preservado em: $backup (apague depois de testar uma geracao)"
    } else {
        $parent = Split-Path -Parent $src
        if ($parent) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
        New-VerifiedJunction $src $dst
        Write-Host "[ACE-Step] Junction criada para novos downloads: $src -> $dst"
    }
}

# ---------------------------------------------------------------- configuracao
function Write-StorageConfig([string]$NewRoot) {
    $dir = Get-ConfigDir
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $file = Get-ConfigFile
    $tmp = "$file.tmp-$PID"
    $text = '@echo off' + "`r`n" + 'set "SOCIAL_NEXUS_MODELS_DIR=' + $NewRoot + '"' + "`r`n"
    [IO.File]::WriteAllText($tmp, $text, [Text.Encoding]::ASCII)
    Move-Item -LiteralPath $tmp -Destination $file -Force
    return $file
}

function Read-YesNo([string]$Question, [bool]$Default) {
    $suffix = if ($Default) { "[S/n]" } else { "[s/N]" }
    $answer = Read-Host "$Question $suffix"
    if ([string]::IsNullOrWhiteSpace($answer)) { return $Default }
    return ($answer.Trim() -match '^(s|sim|y|yes)$')
}

# ---------------------------------------------------------------- principal
function Invoke-StorageManager {
    Write-Host ""
    Write-Host "============================================================"
    Write-Host " Social Nexus - Biblioteca de modelos (gerenciador $StorageManagerVersion)"
    Write-Host "============================================================"
    Write-Host "Os modelos do Social Sound e do Social Music Beat ficam numa pasta so."
    Write-Host "Modelos iguais nas duas ferramentas sao baixados uma unica vez."
    Write-Host "Os programas e ambientes Python continuam onde estao."
    Write-Host ""

    $configured = Read-BatValue (Get-ConfigFile) "SOCIAL_NEXUS_MODELS_DIR"
    if ($Root) {
        $answer = $Root
    } elseif ($NonInteractive) {
        throw "Informe -Root no modo nao interativo."
    } else {
        $default = if ($configured) { $configured } else { Get-DefaultRoot }
        if ($configured) { Write-Host "Biblioteca atual: $configured" }
        else { Write-Host "Dica: se o computador tem mais de um SSD, escolha uma pasta no SSD que nao e o do Windows." }
        $answer = Read-Host "Pasta da biblioteca de modelos [$default]"
        if ([string]::IsNullOrWhiteSpace($answer)) { $answer = $default }
    }
    $newRoot = Assert-SafeRoot $answer.Trim().Trim('"')

    $previousRoot = $null
    if ($configured) {
        $configuredFull = Get-NormalPath $configured
        if (-not $configuredFull.Equals($newRoot, [StringComparison]::OrdinalIgnoreCase)) {
            if (Test-Path -LiteralPath $configuredFull -PathType Container) {
                $previousRoot = $configuredFull
            } elseif (-not $NonInteractive) {
                Write-Warning "A biblioteca anterior ($configuredFull) nao esta acessivel; os modelos dela nao serao movidos."
                if (-not (Read-YesNo "Usar $newRoot mesmo assim?" $false)) { throw [CancelledByUser]::new("Cancelado.") }
            }
        }
    }
    if ($previousRoot -and ((Test-IsSameOrChild $newRoot $previousRoot) -or (Test-IsSameOrChild $previousRoot $newRoot))) {
        throw "A nova pasta nao pode ficar dentro da biblioteca atual (nem o contrario)."
    }
    New-Item -ItemType Directory -Force -Path $newRoot | Out-Null

    # ACE-Step: detecta antes de copiar qualquer coisa, para poder recusar a troca sem efeitos.
    $aceSource = $null
    $acePrevious = if ($previousRoot) { Join-Path $previousRoot "ACE-Step" } else { $null }
    $aceNeedsMove = $acePrevious -and (Test-Path -LiteralPath $acePrevious -PathType Container) -and
                    ((Get-TreeFiles $acePrevious).Files.Count -gt 0)
    if ($App -eq "social-music-beat" -or $aceNeedsMove) { $aceSource = Get-AceStepCheckpointsDir }
    if ($aceNeedsMove) {
        $aceTarget = if ($aceSource) { Get-JunctionTarget $aceSource } else { $null }
        if (-not $aceTarget -or -not $aceTarget.Equals((Get-NormalPath $acePrevious), [StringComparison]::OrdinalIgnoreCase)) {
            throw "A biblioteca atual tem modelos do ACE-Step em $acePrevious, mas a junction do ACE-Step nao foi encontrada. Para nao quebrar o Social Music Beat, a troca foi cancelada. Confira o ACE-Step e rode o configurador pelo Social Music Beat."
        }
    }

    $plan = Get-MigrationPlan $newRoot $previousRoot
    if ($previousRoot -and -not $NonInteractive) {
        Write-Host ""
        Write-Host "A biblioteca sera movida de $previousRoot para $newRoot (inclusive os modelos da outra ferramenta)."
        if (-not (Read-YesNo "Continuar?" $true)) { throw [CancelledByUser]::new("Cancelado.") }
    }
    if ($plan.Count -gt 0) {
        Write-Host ""
        Write-Host "Modelos encontrados fora da biblioteca:"
        foreach ($p in $plan) { Write-Host ("  - {0}: {1} ({2} a copiar)" -f $p.Label, $p.Source, (Format-Size $p.BytesToCopy)) }
        Assert-FreeSpace $plan $newRoot
        if (-not $NonInteractive) {
            Write-Host ""
            Write-Host "Feche o Social Sound e o Social Music Beat antes de continuar (parar.bat)."
            if (-not (Read-YesNo "Copiar estes modelos para $newRoot agora?" $true)) { throw [CancelledByUser]::new("Cancelado. Nada foi alterado.") }
        }
    }

    $moved = New-Object System.Collections.ArrayList
    foreach ($p in $plan) {
        Copy-VerifiedDirectory $p
        [void]$moved.Add($p)
    }

    $aceDestination = Join-Path $newRoot "ACE-Step"
    if ($aceSource -and ($App -eq "social-music-beat" -or $aceNeedsMove)) {
        Install-AceStepJunction $aceSource $aceDestination $moved
    } elseif ($App -eq "social-music-beat") {
        Write-Warning "Nao foi possivel consultar o diretorio de modelos pelo Python do ACE-Step. Os modelos ACE-Step nao foram alterados."
    }

    $configFile = Write-StorageConfig $newRoot
    Write-Host ""
    Write-Host "Configuracao salva em $configFile"
    Write-Host "Destino dos modelos:"
    Write-Host "  Hugging Face: $(Join-Path $newRoot 'HuggingFace')"
    Write-Host "  PyTorch:      $(Join-Path $newRoot 'Torch')"
    Write-Host "  GGUF (LLM):   $(Join-Path $newRoot 'LLM')"
    Write-Host "  Narradores:   $(Join-Path $newRoot 'Narradores')"
    Write-Host "  MARK:         $(Join-Path $newRoot 'Social-Sound\MARK')"
    Write-Host "  llama.cpp:    $(Join-Path $newRoot 'Runtimes\llama.cpp')"
    Write-Host "  Narracoes e musicas prontas: $(Join-Path $newRoot 'SHARED')"
    if ($aceSource) { Write-Host "  ACE-Step:     $aceDestination (junction no caminho original)" }

    $removable = @($moved | Where-Object { $_.Copied -and $_.Conflicts.Count -eq 0 -and -not $_.Tree.HasReparse })
    $kept = @($moved | Where-Object { $_.Copied -and ($_.Conflicts.Count -gt 0 -or $_.Tree.HasReparse) })
    foreach ($k in $kept) {
        Write-Warning "Origem mantida (conflitos ou links internos): $($k.Source)"
    }
    if ($removable.Count -gt 0) {
        $remove = $false
        if ($NonInteractive) {
            $remove = [bool]$RemoveOriginals
        } else {
            Write-Host ""
            if ($removable | Where-Object { $_.SystemCache }) {
                Write-Host "Atencao: os caches do Hugging Face e do PyTorch fora da biblioteca tambem podem ser usados por outros programas, que precisariam baixar de novo."
            }
            $remove = Read-YesNo "As copias foram verificadas. Apagar os originais para liberar espaco?" $true
        }
        foreach ($item in $removable) {
            if (-not $remove) { break }
            try {
                Remove-Item -LiteralPath $item.Source -Recurse -Force
                Write-Host "Origem removida: $($item.Source)"
            } catch {
                Write-Warning "Nao foi possivel remover $($item.Source). Os arquivos ficam como copia de seguranca."
            }
        }
        if (-not $remove) { Write-Host "Os originais foram mantidos. Voce pode apaga-los depois de testar as ferramentas." }
    }

    Write-Host ""
    Write-Host "Concluido. Abra as ferramentas novamente para usar os novos caminhos."
    Write-Host "Se o SSD da biblioteca nao estiver conectado, as ferramentas avisam e nao baixam nada em C: por conta propria."
}

if ($MyInvocation.InvocationName -ne '.') {
    try {
        Invoke-StorageManager
        exit 0
    } catch [CancelledByUser] {
        Write-Host $_.Exception.Message
        exit 2
    } catch {
        Write-Host ""
        Write-Host "ERRO: $($_.Exception.Message)" -ForegroundColor Red
        exit 1
    }
}
