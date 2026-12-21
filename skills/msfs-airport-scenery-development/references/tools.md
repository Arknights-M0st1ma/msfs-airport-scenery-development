# 随附工具

Python 3.9+ 标准库。以下命令为相对路径写法。安装后先把 `scripts/...` 解析为本 Skill 所在目录下的脚本绝对路径，再把项目参数解析成工作区内的绝对路径。不要把模板工程写到全局技能目录。所有命令都不调用模拟器、联网或写入 Git。脚本遇到结构错误返回非零。成功只表示所列检查已执行，必须审看 warnings、review、blocked 和未覆盖层。

## 新工程与证据

```sh
python -B scripts/init_project.py ../airport-work --mode enhance
```

先在 `evidence/evidence.csv` 填写至少一条证据，再执行下列命令。空表会返回 `Empty evidence ledger`。

```sh
python -B scripts/audit_evidence.py ../airport-work/evidence/evidence.csv
```

`--mode` 可选 new、enhance、port。可用 `--ident` 传已证实的标识。只创建不存在的目录和台账，不生成虚构机场或可编译 SDK 框架。已有工程直接引用 `assets` 下的字段模板。

`project.json` 中 null 表示需核实。`ownership.csv` 按层填写原版状态、选择、替代来源和回滚。`facilities.csv` 关联证据 ID；`test-runs.csv` 记录运行条件与验收；`release.md` 是清单模板。`evidence.csv` 使用 UTF-8，拍摄时间和航图有效期分别填；use_scope 取 reference、dependency、licensed、own 或 unknown。许可依据写在 permission_record，允许内部编号，不含敏感文件。local_file 相对证据 CSV 所在目录，填了 sha256 就会校验文件。检查不能判断授权文件真伪、商用权限或成品中是否含受限像素。

## 米制平面与方位

```sh
python -B scripts/geo_check.py ../airport-work/tests/anchors.json
```

把 `project.json` 中已填写的 `coordinates` 对象单独保存为 `tests/anchors.json`。数值均为调用工程提供。输入必须已转为 WGS84 经纬度，数组统一纬度在前、东经为正。平面为沿轴向前、右侧为正，航向为从真北顺时针的度数。
- `origin` 为一对 WGS84 经纬度，`axis_true_deg` 为参考轴。
- `points` 是非空数组，每个对象提供 `id` 与 `lat_lon`。要验差再给独立实测 `expected_m` 二元组及 `tolerance_m`。未给实测值时只计算坐标，`tested` 为零不能称通过。
- 可选 `axis_endpoints` 是有顺序的两对经纬度，计算平面间距、真方位和相对轴的有符号角差。此处不推算跑道编号、法定长度和高程。详细样例见 `scripts/selftest.py`。

采用局部曲率半径一阶近似，超出脚本适用范围会拒绝，短距离也有投影误差。严格或长基线测量使用合适坐标转换和大地测量工具，另验垂直基准。

## SDK 源检查

```sh
python -B scripts/audit_sdk.py ../airport-work/sdk/Project.xml
python -B scripts/audit_sdk.py ../airport-work/sdk/Project.xml --strict-local-network --bitmap-config
```

取 Project 下 Packages/Package，再从项目根读取各 AssetDir。要求所有输入在工程目录内；外部共享库先做获准、完整的私有副本。检查 XML、常见 ModelInfo LOD 声明或隐含命名、GUID 重复、glTF 外部缓冲长度和图像引用、平方高度块、同名机位、近点和本地滑行图。`--near-m` 仅设停车中心提示距离，默认 1 m，不是翼展净距标准。

`--strict-local-network` 仅适用于项目拥有完整常规固定翼路网，要求非车辆等普通停机位可经无向路径到 RUNWAY，且本地廊桥有对应机位。混合继承、特殊机场、多片机场 XML、多个门位键共用或不同 SDK 结构要按实际分支复核。`--bitmap-config` 适用于显式相邻 image.ext.xml 描述约定。工具不验证 GLB 内部、法线、所有扩展、物理朝向、BGL 绘制和实际导航，另用专用工具。无 Airport 的独立美术增强允许零机场记录。

`inventory` 按 `_LOD` 文件名后缀汇总三角形列表，不统计未展开的实例、条带和扇形。PNG 按活跃资源目录的文件路径计一次，以 8 bpp 全 mip 粗估内存。不同文件可能内容重复，全部源贴图不等于实际同时驻留量。未解析的 GLB 及其他图像格式另查。

## 运行包只读检查与打包

```sh
python -B scripts/verify_package.py ../run/Packages/package-id --version 1.0.0 --expect scenery/airport.bgl
python -B scripts/verify_package.py ../run/Packages/package-id --version 1.0.0 --report ../run/_PackageInt/_RPTErrors.xml --expect scenery/airport.bgl --expect scenery/models.bgl --zip ../run/airport-test.zip
```

路径、版本及预期文件按本次实际输出替换。只接受单一 SCENERY 目录、两份根清单与其余逐项登记结构。检查大小、重复、路径、清单外文件；若提供报告则解析 RPTError。打包要求显式版本、同次报告、至少一个必需文件，以及不存在的目标 ZIP 与 .sha256。逐条读取并对比源文件摘要。中途失败时把输出视作无效，另选全新文件名。不能靠脚本确认报告对应本次目录、验证 SDK 返回值或 BGL 语义。对不同报告格式、签名包、分层 Marketplace 产物用其官方验证器。

## 回归演练

```sh
python -B scripts/selftest.py ../airport-work-test
```

在不存在的新目录生成虚构场站、最小数据夹具、合成报告、故障样本和验证摘要。不会启动游戏、替换现有输入、发送文件或生成可安装地景。严禁将夹具当作正式 SDK 样例。
