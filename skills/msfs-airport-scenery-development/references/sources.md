# 技术依据和版本边界

按当前任务打开相应页面，核对实际安装的 SDK、样例和导出器，并记录查阅时间、版本和差异。链接是入口，网站、字段、默认行为和上传政策均可能变化。

| 查证对象 | 优先来源与关键字段 |
|---|---|
| 机场数据 | [各国 AIP 入口索引](https://www.eurocontrol.int/articles/ais-online) 或所在国主管 AIS，以现行官方机场章节、机场图、有效补充资料、机场运营方和现场证据为准。索引本身不能证明有效性。 |
| 高程与影像 | 当地官方测绘元数据、水平与垂直体系、再分发条件。日本示例 [GSI 高程瓦片](https://maps.gsi.go.jp/development/demtile.html)、[地图使用说明](https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html)。不要将该国编码、基准或许可移植到其他数据。 |
| 机场定义 | [Airport XML](https://docs.flightsimulator.com/msfs2024/retail/content-configuration/environment/airports-and-facilities/airport-xml-properties/) 查 DeleteAirport、Runway、IlsReference、TaxiwayParking、Jetway、Vasi、LightPreset 和 EdgeLights。[SimConnect 设施字段](https://docs.flightsimulator.com/msfs2024/retail/programming-apis/simconnect/api-reference/facilities/simconnect_addtofacilitydefinition/) 查回读字段和类型。 |
| 地形与道面 | [Rectangle](https://docs.flightsimulator.com/msfs2024/retail/devmode/editors/scenery-editor/objects/rectangle-objects/) 与 [ProjectedMesh](https://docs.flightsimulator.com/msfs2024/retail/devmode/editors/scenery-editor/objects/projectedmesh-objects/) 查地形、烘焙、绘制顺序、细节贴图和原生材质影响。 |
| 模型与纹理 | [glTF 规范与扩展](https://docs.flightsimulator.com/msfs2024/retail/models-and-textures/plugins/gltf-schemas/)、[纹理技术说明](https://docs.flightsimulator.com/msfs2024/retail/models-and-textures/textures/texturing-technical-information/)、[模型 XML](https://docs.flightsimulator.com/msfs2024/retail/content-configuration/models/model-xml-properties/)、[Debug LODs](https://docs.flightsimulator.com/msfs2024/retail/devmode/menus/debug_info/debug-lods/)、[Khronos Validator](https://github.com/KhronosGroup/glTF-Validator)。保密资产使用本地工具。 |
| 廊桥与光源 | [Jetways](https://docs.flightsimulator.com/msfs2024/retail/models-and-textures/modeling/landscape/jetways/)、[场景配置](https://docs.flightsimulator.com/msfs2024/retail/content-configuration/models/scenery-model-xml-and-cfg-setup/)、[光源方向调试](https://docs.flightsimulator.com/msfs2024/retail/devmode/editors/scenery-editor/menus/the-rendering-menu/)。GSX 另查实际安装版本的用户手册和配置编辑器。 |
| 构建 | [Package Tool](https://docs.flightsimulator.com/msfs2024/retail/sdk-tools/package-tool/package-tool/) 及本机安装版本的帮助、SDK 示例、编译报告和 Package Validator。 |
| 发布 | Flightsim.to [投稿总则](https://flightsim.to/support/article/general-rules-for-user-uploads)、[上传帮助](https://flightsim.to/support/articles/uploading-at-flightsimto)、[上传限制](https://flightsim.to/support/article/upload-limitations-on-flightsim-to)。若帮助页数值互异，以可核实的当前表单及适用条款为准。 |
