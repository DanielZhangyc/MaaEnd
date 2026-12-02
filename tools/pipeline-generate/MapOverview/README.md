# 地图总览与进入确认

使用 zmdmap 的总览点击坐标与多语言关卡名称，生成 `assets/resource/pipeline/SceneManager/SceneMapOverview.json` 和 `assets/resource/pipeline/Interface/SceneMapRegions.json`。

```shell
pnpm generate:MapOverview
pnpm fetch:zmdmap --only region3d --only teleport_anchors --only teleport_cores
node tools/pipeline-generate/MapOverview/generate.mjs
node --test tools/pipeline-generate/MapOverview/generate.test.mjs
```

`pnpm generate:MapOverview` 下载并校验总览、营地和核心数据，再运行生成器。单独执行脚本使用 `tools/zmdmap/data/` 已有的数据。`pnpm generate:SceneTeleport` 也会生成这些地图节点。

## 数据和命名

- 数据结构为 `region01: {name: "四号谷地", area: {map01_lv001: {polygon: [...], click: [455, 478]}}}`。生成器读取地区 `name` 和 `area` 内各地图的 `click`，不保留 `polygon`。
- 总览位置来自 `tools/zmdmap/data/region3d.json`。生成器只用地区的 `name`、`area` 和地图的 `click`。
- 地区名称和非空 `area` 必须存在，坐标必须是 1280×720 基准下的两个整数。不满足时直接报错。
- 总览入口节点按 `__ScenePrivateMapOverview_地区key_EnterMap_地图key` 命名，例如 `__ScenePrivateMapOverview_region01_EnterMap_map01_lv001`，保留“从该地区总览进入目标地图”的语义。
- 点击节点的 `next` 自动指向 `__ScenePrivateMapAnyEnterMap_地区key_地图key_Success`，表示已从任意地图界面进入目标地图，无需逐张地图登记。
- 点击节点的 `desc` 使用“在四号谷地总览界面，点击进入枢纽区地图”这样的描述，地区名来自远端地区 `name`。
- 地图标题取 `teleport_anchors.json` 与 `teleport_cores.json` 的 `levels.<地图 key>.names`。没有名称的地图在点击描述中显示地图编号。

## 流程边界

地区和地图均直接从下载数据中遍历，无需另行登记。生成器生成全部点击节点及其 `next`，并清理数据中已不存在的生成点击节点。

删除点击节点前，生成器检查各文件的 `next`、`on_error` 静态引用，包括 `[JumpBack]`。若仍有引用，生成器会报告位置并在写入前停止。

在已接入的总览里，地图同时具备关卡名和识别用底图时，就能生成确认节点。确认沿用左上角地图标题区域，保留首墩排除「首墩内部」等识别规则。帝江号继续识别左上角的 `O.M.V.` 字样。

总览地图缺少关卡名或底图映射时，生成器保留已有的手写确认，缺少确认则补一个禁用的占位，避免空节点直接命中。

已有地图的地区切换与点击顺序见 `SceneValleyIV.json` 和 `SceneWuling.json`。生成的新地图入口沿用现有地区标签，点击总览坐标后等待目标标题识别成功。
