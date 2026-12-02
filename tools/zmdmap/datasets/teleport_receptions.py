"""帝江号会客室的传送地图标记（``teleport_receptions.json``）。

取 ``LevelMapMark`` 里的 ``mark_ss_reception_teleport``。用 ``MapTeleportValidationDataTable``
核对传送目标关卡。同一坐标可能出现在不同关卡，每条标记按自己的 ID 保留。
``points`` 保存标记和传送 ID、关卡、底图、世界坐标和所在区域的五语名称。
"""

from typing import Any

import msgspec

from ..utils.game_data import level_of, map_of_level
from ..utils.inputs import JsonData, TableCfg
from ..utils.log import logger
from ..utils.tables import LevelMap, LevelMark, TextRef
from .base import Dataset, DatasetError
from .teleport_anchors import area_text_key

RECEPTION_TEMPLATE_ID = "mark_ss_reception_teleport"


class TeleportDestination(msgspec.Struct, frozen=True, rename="camel"):
    scene_id: str = ""
    teleport_reason: str = ""


class MapTeleportValidationData(msgspec.Struct, frozen=True, rename="camel"):
    teleport_validation_datas: dict[str, TeleportDestination] = msgspec.field(
        default_factory=dict[str, TeleportDestination]
    )


class TeleportReceptions(Dataset):
    """帝江号会客室的传送点。"""

    needs_projection = True
    projection_containers = ("points",)

    @classmethod
    def build(cls, table_cfg: TableCfg, json_data: JsonData) -> dict[str, Any]:
        markers = json_data.config("LevelMapMark", dict[str, list[LevelMark]])
        destinations = json_data.config("MapTeleportValidationDataTable", MapTeleportValidationData)
        levels = json_data.level_index()
        text_keys = table_cfg.table("TextTable", TextRef)
        points: list[dict[str, Any]] = []
        for group_id, group_marks in markers.items():
            for mark in group_marks:
                basic = mark.basic_data
                if basic.template_id != RECEPTION_TEMPLATE_ID:
                    continue
                point_id = basic.mark_inst_id
                label = f"会客室传送点 {point_id}"
                level_id = level_of(levels, group_id)
                teleport_id = mark.detailed_data.teleport_validation_id
                destination = destinations.teleport_validation_datas.get(teleport_id or "")
                if level_id is None or destination is None or destination.scene_id != level_id:
                    raise DatasetError(f"{label} 的地图分组 {group_id} 与传送目标 {teleport_id!r} 的关卡对不上")
                if destination.teleport_reason != "ServerGotoSSReception":
                    raise DatasetError(f"{label} 的传送类型不是会客室：{destination.teleport_reason}")

                x, z = basic.pos.x, basic.pos.z
                area_key = area_text_key(json_data.level(level_id, LevelMap), basic, x, z)
                area_ref = text_keys.get(area_key)
                if area_ref is None:
                    raise DatasetError(f"{label} 的区域名 {area_key!r} 不在 TextTable 里")
                points.append(
                    {
                        "id": point_id,
                        "teleport_id": teleport_id,
                        "map": map_of_level(level_id),
                        "level": level_id,
                        "x": x,
                        "z": z,
                        "area_names": cls.plain_names(cls.localized_names(area_ref, table_cfg, label), label),
                    }
                )
        if not points:
            raise DatasetError("LevelMapMark 里没有会客室传送标记")
        points.sort(key=lambda point: int(point["id"]))
        logger.info(f"Built maaend teleport_receptions: {len(points)} points")
        return {"points": points}
