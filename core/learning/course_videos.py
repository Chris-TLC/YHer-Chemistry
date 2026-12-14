"""Optional full lessons. The numbered position in a playlist is not an identity."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from http.client import HTTPException
import json
import re
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class Course:
    bv: str
    cid: int
    title: str
    seconds: int
    start: int | None = None

    @property
    def key(self) -> str:
        # Also bind cached checkpoints to the original title and optional seek.
        identity = [self.bv, self.cid, self.title, self.seconds, self.start]
        return hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:24]

    @property
    def path(self) -> str:
        return f"/api/demo/courses/{self.key}"

    def public_reference(self) -> dict:
        return {"title": self.title, "duration_seconds": self.seconds, "url": self.path}


# Public part metadata, 2026-12-14. Each entry is a topic-level reading-list
# choice, not an assertion about the learner or the first minutes of a lesson.
# Do not substitute an adjacent part when one disappears.
_REVIEW = "BV1aComYMEms"
_BASICS = "BV1Qi4y1R7tW"
TOPIC_COURSES = {
    "元素周期律/周期表": Course(_REVIEW, 29054271575, "【物质结构性质】元素周期律", 7163),
    "分子间作用力/氢键": Course(_REVIEW, 29055191198, "【物质结构性质】分子间的作用力", 5887),
    "分离提纯": Course(_REVIEW, 36237738831, "【化学实验】物质的分离与提纯（上）", 4119),
    "化学平衡": Course(_REVIEW, 32679529765, "【反应原理】化学平衡状态", 6568),
    "化学计量（摩尔/阿伏伽德罗）": Course(_BASICS, 34468005163, "【物质的量】【一化辞典】1.物质的量+阿伏加德罗常数+摩尔质量", 3935),
    "化学键": Course(_REVIEW, 29054602592, "【物质结构性质】共价键", 5046),
    "原子结构": Course(_BASICS, 35830237362, "【原子结构 元素周期律】【一化辞典】1.原子结构+核素+同位素", 3803),
    "反应热/焓变": Course(_REVIEW, 29054076043, "【反应原理】反应热与焓变-知识点梳理", 2970),
    "同分异构体": Course(_BASICS, 38889850860, "【必修二 有机】【一化辞典】3.同系物与同分异构体", 3967),
    "基本操作": Course(_REVIEW, 36182819857, "【化学实验】化学中常考的仪器+物质的保存、取用以及常见事故的安全处理（上）", 4933),
    "弱电解质电离平衡": Course(_REVIEW, 29049228677, "【水溶液离子平衡】弱电解质电离平衡的影响因素", 5253),
    "晶体结构": Course(_REVIEW, 42347200906, "【物质结构性质】晶体类型、结构与性质", 8309),
    "有机推断": Course("BV1UX4y1y7y5", 1127970392, "【必修二】高一有机化合物难点题型：有机推断题", 2664),
    "氧化还原反应": Course(_BASICS, 32883870111, "【氧化还原】【一化辞典】6.氧化还原反应的普遍规律", 4838),
    "氮及其化合物": Course(_REVIEW, 31574656213, "【非金属】氮、磷及其化合物", 6644),
    "氯及其化合物": Course(_REVIEW, 31321296736, "【非金属】氯及其化合物", 4479),
    "烷烃": Course(_BASICS, 38690620403, "【必修二 有机】【一化辞典】2.甲烷与烷烃", 4588),
    "物质分类": Course(_REVIEW, 29045229873, "【物质组成分类转化】物质的组成与分类", 3756),
    "物质检验": Course(_REVIEW, 36532522283, "【化学实验】常见物质的检验+性质强弱的比较方法（上）", 5552),
    "电解质与非电解质": Course(_REVIEW, 29045687055, "【离子反应】电解质与电离", 4523),
    "盐类水解": Course(_REVIEW, 34340997675, "【水溶液离子平衡】盐类水解基本概念+水解平衡常数", 5855),
    "硫及其化合物": Course(_REVIEW, 31414291935, "【非金属】硫及其化合物", 11447),
    "芳香烃": Course(_REVIEW, 29051388015, "【有机化学】芳香烃", 5912),
    "铁及其化合物": Course(_REVIEW, 31015305987, "【金属】铁及其化合物、第Ⅷ族元素钴和镍", 6982),
    "镁铝及其化合物": Course("BV16M4y1P7Kn", 454159748, "1【一化辞典】铝及其化合物", 1212),
}


def _fetch_parts(bv: str) -> list:
    # Called only by the explicit external-link action. No user, session,
    # answer, or diagnostic fields leave the machine.
    request = Request(
        f"https://api.bilibili.com/x/player/pagelist?bvid={bv}",
        headers={"User-Agent": "YHer-Chemistry/2.0 (local course viewer)", "Accept": "application/json"},
    )
    with urlopen(request, timeout=4) as response:
        data = json.loads(response.read(1_000_000))
    if isinstance(data, dict) and data.get("code") == 0 and isinstance(data.get("data"), list):
        return data["data"]
    return []


def checked_url(course: Course) -> str | None:
    """Follow a renumbered CID, but never guess on a new cut, outage or removal."""
    if not re.fullmatch(r"BV[0-9A-Za-z]{10}", course.bv):
        return None
    try:
        parts = _fetch_parts(course.bv)
    except (OSError, HTTPException, ValueError):
        return None
    matches = [part for part in parts if isinstance(part, dict) and part.get("cid") == course.cid]
    if len(matches) != 1:
        return None
    part = matches[0]
    page = part.get("page")
    if (type(page) is not int or not 1 <= page <= len(parts) or parts[page - 1] is not part
            or part.get("part") != course.title or part.get("duration") != course.seconds):
        return None
    url = f"https://www.bilibili.com/video/{course.bv}?p={page}"
    if course.start is not None:
        if not 0 <= course.start < course.seconds:
            return None
        url += f"&t={course.start}"
    return url
