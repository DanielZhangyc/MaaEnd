import entries from "./data.mjs";

const offsets = {
    Center: [
        40,
        40,
        -80,
        -80,
    ],
    Left: [
        140,
        40,
        -80,
        -80,
    ],
    Right: [
        -60,
        40,
        -80,
        -80,
    ],
    Bottom: [
        40,
        -60,
        -80,
        -80,
    ],
};

export default entries.flatMap(({Slot, views}) =>
    views.map((view, index) => ({Slot, Try: index + 1, View: view, Offset: offsets[view]})),
);
