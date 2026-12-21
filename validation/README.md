# v1.0.0 验证记录

Windows · Python 3.9.13 · 标准库离线自测 **25/25**。查看[逐项结果](results.json)。

| 检查对象 | 验证内容 |
| --- | --- |
| Skill 入口 | 格式校验、相对文档链接与模板可读性 |
| 初始化与资料 | 新工程、增强、授权移植，拒绝覆盖，未知许可与依赖条款缺失 |
| 坐标 | 独立控制点、轴线方位和长度，检测镜像错误 |
| SDK 输入 | 有效资源组、路网断开、廊桥关联、灯光预设、高程块、贴图及缓冲引用、三角形计数 |
| 运行包检查 | 模拟编译报告错误、文件大小、重复条目、越界路径、压缩包回读和拒绝覆盖 |
| Skill 安装包 | 单一顶层目录，23 个文件与源码逐项一致，解压后重复自测 |

## 复跑

从仓库根目录执行。选择一个尚不存在的输出目录。脚本仅在该目录生成测试数据。

```sh
python -B -S skills/msfs-airport-scenery-development/scripts/selftest.py ../skill-check
```

检查进程返回码为零，并对比 `../skill-check/tests/results.json` 中的 `passed` 和 `cases` 与[基线](results.json)。部分用例故意破坏输入，按预期拦截才计为通过。测试用压缩包的时间信息可能不同，不用其摘要判断回归。

## 从提交打包

在仓库根目录的 PowerShell 中执行。使用干净、已测试的提交，选择未占用的输出名。用生成的文件在空目录解压，将上方命令中的脚本路径改为解压后的实际路径，再跑一次。

```powershell
$name = 'msfs-airport-scenery-development'
$zip = "$name.zip"
if ((Test-Path $zip) -or (Test-Path "$zip.sha256")) { throw 'Output exists' }
git -c core.autocrlf=false archive --format=zip --prefix="$name/" --output="$zip" "HEAD:skills/$name"
if ($LASTEXITCODE -ne 0) { throw 'Archive failed' }
$hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $zip" | Set-Content -Encoding ascii "$zip.sha256"
```

验证只使用合成数据。未调用真实 SDK 编译器、模拟器、AI 交通或 GSX，未评估视觉质量或执行地景投稿。测试数据不能作为可安装地景。
