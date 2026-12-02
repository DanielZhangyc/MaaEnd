import {resolve} from "node:path";

import {readJsonc} from "../../jsonc.mjs";
import {dataDir} from "../../utils/paths.mjs";

const LEVEL_ID = "base01_lv001";
const {anchors} = readJsonc(resolve(dataDir, "teleport_anchors.json"));
const {points: receptions} = readJsonc(resolve(dataDir, "teleport_receptions.json"));

// 固定入口编号和该点在游戏画面中实测过的找图顺序。
const targets = [
    {
        id: "9800000001",
        slot: 0,
        markers: anchors,
        swipe: "TopLeft",
        views: [
            "Center",
            "Left",
            "Right",
        ],
    },
    // 地图标签按直线距离归给了生活区，此入口沿用基建区的名称。
    {
        id: "9800000002",
        slot: 1,
        markers: anchors,
        name: "基建区",
        swipe: "TopRight",
        views: [
            "Center",
            "Left",
            "Bottom",
        ],
    },
    {
        id: "9800000031",
        slot: 2,
        markers: receptions,
        swipe: "TopLeft",
        views: [
            "Center",
            "Right",
            "Bottom",
        ],
    },
];

export default targets.map(({id, slot, markers, name, swipe, views}) => {
    const matches = markers.filter((point) => point.level === LEVEL_ID && point.id === id);
    if (matches.length !== 1 || matches[0].map !== "base01") {
        throw new Error(`[SceneTeleport] 帝江号 ${LEVEL_ID} 应有且只有一个地图标记 ${id}`);
    }
    const [point] = matches;
    if (!Number.isFinite(point.u) || !Number.isFinite(point.v)) {
        throw new Error(`[SceneTeleport] 帝江号地图标记 ${id} 缺少换算后的底图坐标`);
    }
    const place = name ?? point.area_names?.zh_cn;
    if (!place) {
        throw new Error(`[SceneTeleport] 帝江号地图标记 ${id} 缺少区域名`);
    }
    return {Slot: slot, Place: place, Swipe: swipe, views};
});
