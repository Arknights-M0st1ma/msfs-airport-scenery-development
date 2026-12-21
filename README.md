# MSFS 2024 机场地景开发 Skill

用于新建机场、增强原生机场和移植已获授权的地景。可以从实景调查开始，也可以只处理一个问题，例如机位重复、廊桥不响应、夜间灯光缺失或 SDK 构建失败。

[下载安装包](https://github.com/Arknights-M0st1ma/msfs-airport-scenery-development/releases/latest/download/msfs-airport-scenery-development.zip) · [版本与校验文件](https://github.com/Arknights-M0st1ma/msfs-airport-scenery-development/releases/latest) · [使用入口](skills/msfs-airport-scenery-development/SKILL.md) · [验证记录](validation/README.md)

## 在另一台电脑安装

下载同一版 Release 中的 `msfs-airport-scenery-development.zip` 和 `msfs-airport-scenery-development.zip.sha256`。在下载目录打开 PowerShell，执行以下命令。脚本按 [Codex 用户级目录](https://developers.openai.com/codex/skills/) 安装，遇到已有版本会停止。

```powershell
$ErrorActionPreference = 'Stop'
$name = 'msfs-airport-scenery-development'
$zip = "$name.zip"
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw).Trim() -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'SHA-256 mismatch' }
$root = Join-Path $HOME '.agents/skills'
$target = Join-Path $root $name
if (Test-Path -LiteralPath $target) { throw "Already installed at $target" }
Expand-Archive -LiteralPath $zip -DestinationPath $root
Get-Item -LiteralPath (Join-Path $target 'SKILL.md')
```

已有同名 Skill 时，先确认客户端实际使用的目录，备份本地改动后整目录换版。只保留一个启用副本。如果使用其他兼容客户端，把 ZIP 内的同名目录放到其技能目录即可。GitHub 自动生成的 Source code 压缩包包含整个仓库，手动安装时只取 `skills/msfs-airport-scenery-development/`。

## 开始使用

在目标工程中打开 Codex。如果列表未更新，重启客户端。输入 `$msfs-airport-scenery-development` 并说明要完成的工作，例如

> $msfs-airport-scenery-development 为当前机场建立增强工程，先核实资料日期、使用许可和原生设施分工，再建立地形与建筑控制点。

> $msfs-airport-scenery-development 排查夜间滑行道灯和廊桥问题。先追踪实际生效的 XML 和模型引用，再给出最小修改与实机复测步骤。

配套脚本使用 Python 3.9+ 标准库。可在仓库根目录执行以下命令，为全新工作目录创建台账和模板。`--mode` 支持 `new`、`enhance`、`port`。这一步不会生成可编译的机场。

```sh
python -B skills/msfs-airport-scenery-development/scripts/init_project.py ../airport-work --mode enhance
```

## 源码与迭代

| 目录 | 用途 |
| --- | --- |
| [SKILL.md](skills/msfs-airport-scenery-development/SKILL.md) | 工作顺序、任务分流和交付标准 |
| [agents](skills/msfs-airport-scenery-development/agents) | Codex 显示名称与调用提示 |
| [references](skills/msfs-airport-scenery-development/references) | 测量、建模、道面、设施、灯光、实机验收与发布 |
| [assets](skills/msfs-airport-scenery-development/assets) | 项目参数、资料、设施、分工、测试与发布模板 |
| [scripts](skills/msfs-airport-scenery-development/scripts) | 初始化、证据与坐标核查、SDK 输入审计、包检查、自测。详见[工具手册](skills/msfs-airport-scenery-development/references/tools.md) |
| [validation](validation) | 可复跑的测试步骤与逐项结果 |

修改源码后先[复跑测试](validation/README.md)，再从同一提交打包。保留安装包顶层的技能目录，避免把测试产物放进安装包。

本仓库仅提供开发工作流和辅助工具。外部影像、航图、模型及移植内容需分别核实使用权限。机场编译需要适配的 MSFS 2024 SDK，运行效果和交互仍需在模拟器中验证。
