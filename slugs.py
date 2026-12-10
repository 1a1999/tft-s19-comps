# -*- coding: utf-8 -*-
"""阵容名 → 静态页 slug（ASCII，供 /comps/<slug>.html 使用）。

手写映射比自动转拼音可靠：阵容名里混着英文缩写（K/DA）、& 和生僻字，
自动转换要么丢字要么撞车。新补丁出现新阵容时，未映射的会回退成
"<端>-c<序号>"，不影响构建，只是 URL 不好看。
"""
import hashlib
import re

# 键是完整阵容名（含 · 与 &），值是 slug 主体，端前缀由 slug_for 补。
MANUAL = {
    # 云顶（实测）
    "合奏·娑娜&史密奇": "hezou-suona-smichi",
    "古典乐·弗拉基米尔&烬": "gudian-yue-vladimir-jhin",
    "五杀乐队·莫德凯撒&凯尔": "wusha-mordekaiser-kayle",
    "舞者·佛耶戈&贝蕾亚": "wuzhe-viego-briar",
    "高能流行·萨勒芬妮&吉格斯": "gaoneng-seraphine-ziggs",
    "天才·玛尔扎哈&拉露恩": "tiancai-malzahar-alune",
    "K/DA·奇亚娜&伊芙琳": "kda-qiyana-evelynn",
    "护卫·贾克斯&内瑟斯": "huwei-jax-nasus",
    "海之歌·艾希&璐璐": "haige-ashe-lulu",
    "摇滚恶魔·薇恩&格雷福斯": "yaogun-vayne-graves",
    "心之钢·拉露恩&阿狸": "xinzhi-gang-alune-ahri",
    "大触打击乐·德莱文&卡莎": "dachu-draven-kaisa",
    # 金铲铲（攻略口径）
    "真实伤害·赛娜": "zhenshang-senna",
    "爵士·金克丝": "jueshi-jinx",
    "合奏·娑娜": "hezou-suona",
    "离子火花·金克丝": "lizi-huohua-jinx",
    "高能流行·吉格斯": "gaoneng-ziggs",
    "编舞·阿狸": "bianwu-ahri",
    "天才·玛尔扎哈": "tiancai-malzahar",
    "摇滚射手·薇恩": "yaogun-vayne",
    "爵士·泽丽": "jueshi-zeri",
}

END_PREFIX = {"pc": "pc", "jcc": "jcc"}


def slug_for(end, name, idx=0):
    """返回形如 pc-hezou-suona 的 slug，全局唯一。"""
    pre = END_PREFIX.get(end, "x")
    body = MANUAL.get(name)
    if not body:
        # 回退：取能用的 ASCII 字符，全中文时用短哈希
        raw = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        body = raw if len(raw) >= 4 else "c%02d-%s" % (idx + 1, hashlib.md5(name.encode()).hexdigest()[:6])
    return "%s-%s" % (pre, body)
