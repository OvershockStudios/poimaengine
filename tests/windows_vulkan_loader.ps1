# SPDX-License-Identifier: Apache-2.0
param([Parameter(Mandatory)][string]$OutputDirectory)

$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot '..\desktop\Poima.Editor\WindowsVulkanLoader.cs'
New-Item -ItemType Directory -Path $OutputDirectory | Out-Null
Copy-Item -LiteralPath $source -Destination $OutputDirectory
@'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
</Project>
'@ | Set-Content (Join-Path $OutputDirectory 'LoaderCheck.csproj')
@'
using Poima.Editor;

WindowsVulkanLoader.RequireSystemLoader();
try
{
    WindowsVulkanLoader.RequireSystemLoader("poima-loader-test-" + Guid.NewGuid() + ".dll");
    throw new Exception("The isolated missing loader was accepted.");
}
catch (VulkanLoaderUnavailable error)
{
    if (!error.Message.Contains("vulkan-1.dll") || !error.Message.Contains("graphics driver") ||
        !error.Message.Contains("reopen Poima"))
        throw new Exception("The failure omitted recovery instructions.", error);
}
WindowsVulkanLoader.RequireSystemLoader();
Console.WriteLine("System Vulkan loader, missing-module diagnosis and retry passed.");
'@ | Set-Content (Join-Path $OutputDirectory 'Program.cs')
& dotnet run --project (Join-Path $OutputDirectory 'LoaderCheck.csproj')
if ($LASTEXITCODE -ne 0) { throw "Vulkan loader check exited $LASTEXITCODE." }
