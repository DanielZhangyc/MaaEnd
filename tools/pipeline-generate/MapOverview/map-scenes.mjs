// 游戏地图标题使用 LevelDescTable 的显示名，常规地图共用左上角标题位置。
const TITLE_ROI = [
    0,
    0,
    250,
    60,
];
const OVERVIEW_ROI = [
    -450,
    -150,
    350,
    150,
];

// 研究园的标题可能只读出一部分，沿用原有的识别文字。
const SCIENCE_PARK_PATTERNS = {zh_cn: "源石|研究园", zh_tw: "源石|研究園", ja_jp: "源石|研究パーク"};

function titlePatterns(levelId, names, matchEnding) {
    const values = Object.entries(names).map(
        ([
            locale,
            name,
        ]) => {
            const literal = name.replace(/[.*+?^$(){}|[\]\\]/g, "\\$&");
            const pattern = locale === "en_us" ? literal.replace(/\s+/g, "\\s*") : literal;
            if (levelId === "map01_lv005" && SCIENCE_PARK_PATTERNS[locale]) {
                return SCIENCE_PARK_PATTERNS[locale];
            }
            const title = matchEnding ? `^.*${pattern}\\s*$` : pattern;
            return locale === "en_us" ? `(?i)${title}` : title;
        },
    );
    return [...new Set(values)];
}

function buildNewMapEntry({regionKey, region, levelId, prefix, target, inMap, success}) {
    const enter = `__ScenePrivateMapAnyEnterMap${prefix}`;
    const overview = `__ScenePrivateMapOverviewEnterMap${prefix}`;
    return {
        entry: {
            desc: `从任意界面进入${target}地图界面`,
            pre_delay: 0,
            post_delay: 0,
            rate_limit: 0,
            next: [
                enter,
                "[JumpBack]SceneEnterMapAny",
            ],
        },
        scenes: {
            [enter]: {
                desc: `在任意地图界面，进入${target}地图`,
                recognition: "And",
                all_of: ["InMapAny"],
                pre_delay: 0,
                post_delay: 0,
                rate_limit: 0,
                next: [
                    success,
                    overview,
                    "[JumpBack]__ScenePrivateMapAnyEnterMapOverview",
                ],
            },
            [overview]: {
                desc: `在地图总览界面，进入${target}地图`,
                recognition: {
                    type: "TemplateMatch",
                    param: {
                        roi: OVERVIEW_ROI,
                        template: [
                            `SceneManager/MapOverview${regionKey}Choose.png`,
                            `SceneManager/MapOverview${regionKey}NotChoose.png`,
                        ],
                        threshold: 0.9,
                    },
                },
                pre_delay: 0,
                post_delay: 0,
                rate_limit: 0,
                next: [
                    `[JumpBack]__ScenePrivateMapOverviewSwitchMapOverview${regionKey}`,
                    `__ScenePrivateMapOverview_${region.overview}_EnterMap_${levelId}`,
                ],
            },
            [`__ScenePrivateMap${prefix}EnterWorldAnchorWithPick`]: {
                desc: `在${target}地图界面，进入[锚点]大世界`,
                recognition: "And",
                all_of: [inMap],
                pre_delay: 0,
                post_delay: 0,
                rate_limit: 0,
                next: [
                    "__ScenePrivateMapTeleportSuccess",
                    "[JumpBack]SceneMapLayerSwitchToMain",
                    "[JumpBack]__ScenePrivateMapZoomOut",
                    "[JumpBack][Anchor]__ScenePrivateMapTeleportPickAnchor",
                ],
            },
        },
    };
}

export function buildMapScenes(levels, shipName) {
    const interfaces = {};
    const scenes = {};
    for (const map of levels) {
        const {levelId, regionKey, region, level, names, prefix} = map;
        const target = `${region.name}-${names.zh_cn}`;
        const inMap = `InMap${prefix}`;
        const success = `__ScenePrivateMapAnyEnterMap_${region.overview}_${levelId}_Success`;
        const title = {
            roi: TITLE_ROI,
            // 防止把「首墩内部」认成「首墩」，新接入的地图也校验标题结尾。
            expected: titlePatterns(levelId, names, level.generated_map || levelId === "map02_lv004"),
        };
        interfaces[inMap] = {
            desc: `在${target}地图界面`,
            recognition: "And",
            all_of: [
                "InMapAny",
                {recognition: "OCR", ...title},
            ],
        };
        // 四号谷地的既有入口已检查地图画面，成功节点保留直接读标题的行为。
        const recognition =
            regionKey === "ValleyIV" && !level.generated_map
                ? {recognition: {type: "OCR", param: title}}
                : {recognition: "And", all_of: [inMap]};
        scenes[success] = {
            desc: `在地图界面，成功进入${target}地图`,
            ...recognition,
            pre_wait_freezes: 100,
            pre_delay: 0,
            post_delay: 0,
        };
        if (level.generated_map) {
            const {entry, scenes: enterScenes} = buildNewMapEntry({...map, target, inMap, success});
            interfaces[`SceneEnterMap${prefix}`] = entry;
            Object.assign(scenes, enterScenes);
        }
    }

    // 帝江号地图用舰名前的 O.M.V. 标记，识别区域和容错沿用现有配置。
    if (shipName) {
        const name = shipName.replace(/^O\.M\.V\./, "");
        interfaces.InMapDijiang = {
            desc: `在${name}地图界面`,
            recognition: "And",
            all_of: [
                "InMapAny",
                {
                    recognition: "OCR",
                    roi: [
                        0,
                        0,
                        350,
                        220,
                    ],
                    expected: ["[Oo0].?[Mm].?[Vv]"],
                },
            ],
        };
        scenes.__ScenePrivateMapAnyEnterMapDijiangSuccess = {
            desc: `在地图界面，成功进入${name}地图`,
            recognition: "And",
            all_of: ["InMapDijiang"],
            pre_delay: 0,
            post_delay: 0,
        };
    }
    return {interfaces, scenes};
}
