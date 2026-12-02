# 地图传送点

普通锚点、基建核心和据点使用 zmdmap 换算好的底图坐标。传送时由 `MapFind` 确认画面上的图标。帝江号按游戏标记匹配舰桥、基建区和会客室，沿用各自已经配置的找图和滑动流程。

| 文件 | 内容 |
| --- | --- |
| `assets/resource/pipeline/SceneManager/SceneTeleportAnchor.json` | 在大地图上确认传送图标并点击的 `MapFind` 节点 |
| `assets/resource/pipeline/Interface/SceneTeleportAnchor.json` | 普通锚点、基建核心和据点的传送入口 |
| `assets/resource/pipeline/SceneManager/SceneTeleportDijiang.json` | 帝江号的查找图标节点 |
| `assets/resource/pipeline/Interface/SceneTeleportDijiang.json` | 帝江号的定点传送入口 |

这些文件每次由生成器重写。帝江号的模板和入口编号在 `Dijiang/` 里维护。

## 运行方式

```bash
# 在仓库根目录运行
pnpm generate:SceneTeleport
```

命令下载地图总览、营地、核心和会客室数据，登记新增地图和营地，生成地图确认与传送节点。[地图总览生成规则](../MapOverview/README.md) 说明了进入地图的流程。

## `anchors.json`

- `regions` 记录大区默认底图 `map`、总览编号 `overview` 与大区名 `name`。MapFind 的区域名按 zmdmap 的底图换算信息解析。
- `levels`：关卡 → 所属大区（`region`）、子区域名（`sub_region`，拼进节点名）、`anchors`（地名 → 营地 ID）。
  地名就是入口节点名末尾那段，其它任务按名字引用入口，已登记的地名不要改。新营地由同步脚本按所在区域的英文名起名，同一子区域里重名的按相对方位加 `North` / `South` / `East` / `West`，仍撞名再接数字；登记后游戏改译名也不跟着变。
- `generated_map` 表示由生成器维护该关卡的地图入口和地图内传送步骤。遂明等独立地图用 `map` 写明自己的底图。
- `manual`：仍由手写节点处理的营地，只占名字、不生成。
- `core_entries`：按游戏标记 ID 保留已发布的核心点入口名和识别间隔。新核心默认使用 `CoreIcon` 后缀，据点默认使用 `SettlementCoreIcon`。

## desc

子区域名取关卡名；区域名取营地所在的有名字的地下层，否则取同关卡地图上离营地最近的地名。同一关卡里区域名相同的几个营地，按各自相对它们中心的方位加「东侧 / 西侧 / 南侧 / 北侧」区分。

## 新增子区域

只要子区域出现在已接入地区的地图总览里，并且有可识别的底图和关卡名，生成器就会登记关卡并生成地图入口。总桩办公室与首墩内部等经父地图打开的子图需要各自的切图按钮识别。
