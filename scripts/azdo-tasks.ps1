#!/usr/bin/env pwsh
# Azure DevOps Boards task-card automation for gen-capstone.
# Purpose: standard, auditable management of the group's work items.
# No credentials are stored. Auth is the current Azure CLI sign-in, and new cards
# are assigned to that signed-in person unless -AssignedTo names someone else, so
# the same script works for ZulhardyR, AndrewL and AgnesT.

[CmdletBinding()]
param(
    [Parameter(Position = 0)][string]$Command,
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$ArgList
)

$ErrorActionPreference = 'Stop'

$OrgUrl = 'https://dev.azure.com/ZulhardyR'
$Project = 'gen-capstone'
$ProjectId = '235fd02f-80f6-45f2-8d9a-207415c93a43'
$RepoId = '648ccd09-bee1-4424-a884-8704a4a0beef'
$AdoResource = '499b84ac-1321-427f-aa17-267ca6975798'
$ApiVersion = '7.1'
$WorkItemType = 'Issue'

function Get-DefaultAssignee {
    $name = (az account show --query user.name -o tsv).Trim()
    if (-not $name) { throw 'Not signed in to the Azure CLI. Run: az login' }
    $name
}

function Get-AdoToken {
    (az account get-access-token --resource $AdoResource --query accessToken -o tsv).Trim()
}

function Invoke-AdoRest {
    param(
        [Parameter(Mandatory)][string]$Method,
        [Parameter(Mandatory)][string]$Path,
        $Body,
        [string]$ContentType = 'application/json-patch+json'
    )
    $token = Get-AdoToken
    $headers = @{ Authorization = "Bearer $token" }
    $uri = "$OrgUrl/$Project/_apis/$Path"
    if ($null -ne $Body) {
        $headers['Content-Type'] = $ContentType
        $json = $Body | ConvertTo-Json -Depth 12 -Compress
        if ($ContentType -like '*patch*' -and -not ($Body -is [array] -and $Body.Count -gt 1)) {
            $json = '[' + $json + ']'
        }
        Invoke-RestMethod -Method $Method -Uri $uri -Headers $headers -Body $json
    }
    else {
        Invoke-RestMethod -Method $Method -Uri $uri -Headers $headers
    }
}

function Format-WorkItem {
    param($Item)
    $f = $Item.fields
    $assigned = if ($f.'System.AssignedTo') { $f.'System.AssignedTo'.displayName } else { '<unassigned>' }
    "{0}`t{1}`t{2}`t{3}`t{4}" -f $Item.id, $f.'System.WorkItemType', $f.'System.State', $assigned, $f.'System.Title'
}

function Show-AuthCheck {
    $token = Get-AdoToken
    $cd = Invoke-RestMethod -Method Get -Uri "$OrgUrl/_apis/connectionData?api-version=7.1-preview.1" -Headers @{ Authorization = "Bearer $token" }
    $user = $cd.authenticatedUser
    "Organization : $OrgUrl"
    "Project      : $Project"
    "Authenticated: $($user.id)"
    "Token source : Azure CLI (az account get-access-token)"
}

function Show-WorkItems {
    $wiql = @{ query = 'SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project ORDER BY [System.Id]' }
    $found = Invoke-AdoRest -Method Post -Path "wit/wiql?api-version=$ApiVersion" `
        -Body $wiql -ContentType 'application/json'
    $allIds = @($found.workItems | ForEach-Object { $_.id })
    $items = @()
    for ($i = 0; $i -lt $allIds.Count; $i += 200) {
        $chunk = $allIds[$i..([Math]::Min($i + 199, $allIds.Count - 1))] -join ','
        $items += (Invoke-AdoRest -Method Get -Path "wit/workitems?ids=$chunk&api-version=$ApiVersion").value
    }
    "ID`tType`tState`tAssignedTo`tTitle"
    $items | Sort-Object id | ForEach-Object { Format-WorkItem -Item $_ }
}

function Show-WorkItem {
    param([int]$Id)
    $uri = "wit/workitems/$Id" + '?$expand=all' + "&api-version=$ApiVersion"
    $item = Invoke-AdoRest -Method Get -Path $uri
    $f = $item.fields
    $assigned = if ($f.'System.AssignedTo') { $f.'System.AssignedTo'.displayName } else { '<unassigned>' }
    "Title              : $($f.'System.Title')"
    "Type / State       : $($f.'System.WorkItemType') / $($f.'System.State')"
    "AssignedTo         : $assigned"
    "Description        : $($f.'System.Description')"
    "AcceptanceCriteria : $($f.'Microsoft.VSTS.Common.AcceptanceCriteria')"
    if ($item.relations) {
        'Links              :'
        $item.relations | ForEach-Object {
            $name = if ($_.attributes) { $_.attributes.name } else { '' }
            "  - $($_.rel) | $name | $($_.url)"
        }
    }
}

function New-WorkItem {
    param(
        [Parameter(Mandatory)][string]$Title,
        [string]$Description,
        [string]$AcceptanceCriteria,
        [string]$AssignedTo,
        [ValidateSet('To Do', 'Doing', 'Done')][string]$State = 'To Do'
    )
    if (-not $AssignedTo) { $AssignedTo = Get-DefaultAssignee }
    $patch = @(
        @{ op = 'add'; path = '/fields/System.Title'; value = $Title }
        @{ op = 'add'; path = '/fields/System.Description'; value = $Description }
        @{ op = 'add'; path = '/fields/Microsoft.VSTS.Common.AcceptanceCriteria'; value = $AcceptanceCriteria }
        @{ op = 'add'; path = '/fields/System.AssignedTo'; value = $AssignedTo }
    )
    if ($State -ne 'To Do') {
        $patch += @{ op = 'add'; path = '/fields/System.State'; value = $State }
    }
    $path = 'wit/workitems/' + '$' + $WorkItemType + "?api-version=$ApiVersion"
    $created = Invoke-AdoRest -Method Post -Path $path -Body $patch
    if ($AssignedTo) {
        $assignPatch = @(
            @{ op = 'add'; path = '/fields/System.AssignedTo'; value = $AssignedTo }
        )
        Invoke-AdoRest -Method Patch -Path ("wit/workitems/$($created.id)?api-version=$ApiVersion") -Body $assignPatch | Out-Null
    }
    "Created #$($created.id): $($created.fields.'System.Title')"
}

function Set-WorkItemState {
    param(
        [Parameter(Mandatory)][int]$Id,
        [Parameter(Mandatory)][ValidateSet('To Do', 'Doing', 'Done')][string]$State
    )
    $patch = @(
        @{ op = 'add'; path = '/fields/System.State'; value = $State }
    )
    $uri = "wit/workitems/$Id" + "?api-version=$ApiVersion"
    $updated = Invoke-AdoRest -Method Patch -Path $uri -Body $patch
    "Work item #$($updated.id) -> $($updated.fields.'System.State')"
}

function Set-WorkItemFields {
    param(
        [Parameter(Mandatory)][int]$Id,
        [string]$Title,
        [string]$Description,
        [string]$AcceptanceCriteria
    )
    $patch = @()
    if ($Title) { $patch += @{ op = 'add'; path = '/fields/System.Title'; value = $Title } }
    if ($Description) { $patch += @{ op = 'add'; path = '/fields/System.Description'; value = $Description } }
    if ($AcceptanceCriteria) { $patch += @{ op = 'add'; path = '/fields/Microsoft.VSTS.Common.AcceptanceCriteria'; value = $AcceptanceCriteria } }
    if (-not $patch.Count) { throw 'Provide at least one of -Title, -Description or -AcceptanceCriteria.' }
    $uri = "wit/workitems/$Id" + "?api-version=$ApiVersion"
    $updated = Invoke-AdoRest -Method Patch -Path $uri -Body $patch
    "Updated work item #$($updated.id): $($updated.fields.'System.Title')"
}

function Add-ArtifactLink {
    param(
        [Parameter(Mandatory)][int]$Id,
        [Parameter(Mandatory)][string]$Rel,
        [Parameter(Mandatory)][string]$Url,
        [string]$Name = ''
    )
    $value = @{ rel = $Rel; url = $Url }
    if ($Name) { $value['attributes'] = @{ name = $Name } }
    $patch = @(
        @{ op = 'add'; path = '/relations/-'; value = $value }
    )
    $uri = "wit/workitems/$Id" + "?api-version=$ApiVersion"
    $updated = Invoke-AdoRest -Method Patch -Path $uri -Body $patch
    "Linked to work item #$($updated.id): $Name"
}

function Add-PullRequestLink {
    param([int]$Id, [int]$PullRequestId)
    $url = "vstfs:///Git/PullRequestId/$ProjectId" + '%2F' + "$RepoId" + '%2F' + "$PullRequestId"
    $name = 'Pull Request'
    Add-ArtifactLink -Id $Id -Rel 'ArtifactLink' -Url $url -Name $name
}

function Add-BranchLink {
    param([int]$Id, [string]$Ref)
    $encoded = [uri]::EscapeDataString($Ref)
    $url = "vstfs:///Git/Ref/$ProjectId/$RepoId/$encoded"
    $name = 'Branch'
    Add-ArtifactLink -Id $Id -Rel 'ArtifactLink' -Url $url -Name $name
}

function Add-CommitLink {
    param([int]$Id, [string]$CommitId)
    $url = "vstfs:///Git/Commit/$ProjectId" + '%2F' + "$RepoId" + '%2F' + "$CommitId"
    $name = 'Fixed in Commit'
    Add-ArtifactLink -Id $Id -Rel 'ArtifactLink' -Url $url -Name $name
}

switch ($Command) {
    'auth-check' { Show-AuthCheck }
    'list' { Show-WorkItems }
    'show' { Show-WorkItem -Id ([int]$ArgList[0]) }
    'new' {
        $parsed = @{}
        for ($i = 0; $i -lt $ArgList.Count; $i++) {
            if ($ArgList[$i] -like '-*') {
                $key = $ArgList[$i].TrimStart('-')
                $parsed[$key] = $ArgList[++$i]
            }
            else { $parsed['Title'] = $ArgList[$i] }
        }
        $targetState = if ($parsed['State']) { $parsed['State'] } else { 'To Do' }
        $targetUser = if ($parsed['AssignedTo']) { $parsed['AssignedTo'] } else { Get-DefaultAssignee }
        New-WorkItem -Title $parsed['Title'] `
            -Description $parsed['Description'] `
            -AcceptanceCriteria $parsed['AcceptanceCriteria'] `
            -AssignedTo $targetUser `
            -State $targetState
    }
    'set-state' { Set-WorkItemState -Id ([int]$ArgList[0]) -State $ArgList[1] }
    'update' {
        $parsed = @{}
        for ($i = 0; $i -lt $ArgList.Count; $i++) {
            if ($ArgList[$i] -like '-*') {
                $key = $ArgList[$i].TrimStart('-')
                $parsed[$key] = $ArgList[++$i]
            }
        }
        Set-WorkItemFields -Id ([int]$parsed['Id']) `
            -Title $parsed['Title'] `
            -Description $parsed['Description'] `
            -AcceptanceCriteria $parsed['AcceptanceCriteria']
    }
    'link-pr' { Add-PullRequestLink -Id ([int]$ArgList[0]) -PullRequestId ([int]$ArgList[1]) }
    'link-branch' { Add-BranchLink -Id ([int]$ArgList[0]) -Ref $ArgList[1] }
    'link-commit' { Add-CommitLink -Id ([int]$ArgList[0]) -CommitId $ArgList[1] }
    default {
        "Usage: .\scripts\azdo-tasks.ps1 <auth-check|list|show|new|update|set-state|link-pr|link-branch|link-commit> ..."
    }
}
