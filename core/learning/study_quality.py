"""Student-view safeguards for the bundled v4.1 snapshot, not alignment decisions."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .item_catalog import CatalogItem


# Pause these families pending source review. Never edit the bank, infer missing
# values from a solution, or silently replace a disputed answer key.
PENDING = {
    "2de28c82037d3bd8d041285b69f25f6b24e71c72": "上海 B 卷第 2 题：原卷与题库答案冲突",
    "f1d94c7c6c9cd9577de1b366cbd9941155132f1e": "松江第 15 题：缺装置图",
    "0a412bb27dd1c3def9882c64baabb43c6bbc2d5e": "缺反应柱 B 装置",
    "a129ae576a22aaf11e4ddc75e723c7f6e4213a7d": "缺合成路线中的 A",
    "7fbcf9d8fc418322a338cd7df3ea7eddc719fa7a": "缺系列操作流程",
    "579ebab9fbdca3a201c56aab70b062c894028b05": "缺洗涤前的流程",
    "c4764cf15595911d010bd5d604dc25ffa2a15f71": "缺尿素性质表",
    "f834b811f8bb7a0386fbffbca91e180b24e5d99d": "缺加热搅拌流程",
    "ad313ccb937e6f16be1b5e567e1f1c7333cf97d5": "缺加热装置上下文",
    "3968f9d0abb4b3584702fbfe223d5d8effffb7f0": "缺待比较的结构式",
    "37f52878778cf68f6a962dbaa3476354f565118e": "缺化合物 D",
    "433175f25f7ba7024321cbcb39ce43d070a358e4": "缺化合物 B",
    "1fb38ec6c124eee1ca809fad678f64b1b02c5f40": "缺化合物 F",
    "a8deea1193fb6956e3e1f80013121fd0ded4c9a9": "缺步骤④",
    "22b93912188b1d943cb9d8167b9b3f1ef0b62889": "缺除杂装置 B",
    "1c65d9a752ac83feb46c054f3c0e3c8ea6c09281": "缺反应③",
    "24c839b652c7247b8a59e40d34d379db298c3ae3": "缺反应③",
    "4c833cd75fcc0fc090ebfca7c1a40577adbb7264": "缺 A、B 的结构",
    "6269dfceccc90c68074cbb78eff81fb178c24f68": "缺化合物 A",
    "4a38e2e9a5355a2d38112fe7e76b34740fe1b5d8": "缺 A 到 B 的路线",
    "659664480325c6e6b40074b65acd7c51545a52da": "缺 GaN 晶胞",
    "da2f0db832fddec1c9ff7f747837f116d0ead3d4": "缺 GaN 晶胞",
    "8dac76b5c7c5223de94e792670d99030509f3d81": "缺碳化钛晶胞",
    "f6b2d005d77f11264bca307b35190380d1de0da0": "缺反应条件",
    "840719725b23abb36c6d53040ef6b36fa4703aeb": "缺反应图",
    "3a3894a477335d8a4cdba3c8f1e59d5424752f45": "缺甲酸分解数据",
    "694da62e2e3b5c7ebe19a96b01516c674c0d719b": "缺甲烷转化反应",
    "0170b53d6139970f9d519e5c12eb4d24dda92c6b": "缺 CO 吸收条件",
    "2d1dce0ee9d5759c4aa3533beb7d7d8114e74a46": "缺转化历程",
    "1aabac0bfe08235b8cf263746cbe9081608c9818": "缺所指反应",
}

# In the bundled bank use only standalone short-answer practice. Otherwise the
# existing planner can use a deterministic item or skip practice entirely.
SELF_CHECK = frozenset({
    "8a5264b10e0bb7a1c0f6a0ebeb1456e6ad0ad3a9",  # N、P、As
    "fe12fdece4540e2de935d122b782f93588552100",  # NH3、PH3
    "d4195de6cc730d7fb422a06d5b07c6a4c1e3e4fb",  # Cu2O、CuCl
    "e70df88993694f368252c7bd1519c5140dcd9342",  # 电子云
    "3c7dac6ffeb89ea6d6e2ec754e416300232eeeae",  # Cu2O、Cu2S
    "b452fd666e8502aa366341557d1e8a53c28ae7f9",  # NaH
    "929dd695dacf6817725bee560894353fd02ad9a8",  # 氯气制备
    "346ff3e322d6500cb0a4af347001bb5d3db91d31",  # 淀粉检验
    "244731d5811f7b3e8d5557c92967d9b46c65872f",  # Na2S
    "5a48208461202bc3d6dedc15b89144e52cef4501",  # 酸雨
})

# 松江 2024–25 二模，原卷第 16 题后、第 17 题前的共用材料。
TITRATION = "4581b2584ceee22885cf2291e6cb8c1bd1f76b31"
_ORIGINAL = "17. 该绿锈样品中Fe2+为___________mol。"
_RENDERED = "17. 该绿锈样品中Fe²⁺为___________mol。"
_MATERIAL = (
    "取一定质量的绿锈样品，完全溶于过量稀硫酸，配成 250 mL 溶液。取其中 25.00 mL，"
    "用 0.0100 mol·L⁻¹ 酸性 KMnO₄ 标准溶液滴定，到达终点时消耗 20.00 mL。",
    "5Fe²⁺ + MnO₄⁻ + 8H⁺ = 5Fe³⁺ + Mn²⁺ + 4H₂O",
)


def _paragraph(text: str) -> dict:
    return {"para": [{"type": "text", "text": text}]}


def with_context(item: CatalogItem) -> CatalogItem:
    if item.item_id == TITRATION and item.stem_text == _ORIGINAL and item.stem_blocks == (
        _paragraph(_RENDERED),
    ):
        text = (*_MATERIAL, _RENDERED)
        return replace(item, stem_text="\n".join(text), stem_blocks=tuple(map(_paragraph, text)))
    return item


def pending_reason(item: CatalogItem) -> str | None:
    if item.item_id == TITRATION:
        text = (*_MATERIAL, _RENDERED)
        if item.stem_text != "\n".join(text) or item.stem_blocks != tuple(map(_paragraph, text)):
            return "缺绿锈滴定材料"
    return PENDING.get(item.item_id)


def option_steps(item: CatalogItem) -> list[str]:
    """Only expand the checked 崇明 Q14 when all four verdicts agree with the key."""
    if (item.item_id != "a49693244d225d03e4828322eb328cec024dfb2d"
            or len(item.analysis_blocks) != 6 or len(item.answer_values) != 1):
        return []
    lines = []
    for block in item.analysis_blocks:
        nodes = block.get("para") or []
        if len(nodes) != 1 or nodes[0].get("type") != "text":
            return []
        lines.append(nodes[0]["text"].strip())
    key = item.answer_values[0]
    if lines[0] != "【解析】" or lines[-1] != f"故选{key}。":
        return []
    steps = [s.removeprefix("【详解】") for s in lines[1:-1]]
    for letter, step in zip("ABCD", steps):
        verdict = "正确" if letter == key else "错误"
        if not re.fullmatch(rf"{letter}．.+，{letter}{verdict}；", step):
            return []
    return steps
