# -*- coding: utf-8 -*-
"""wb-graphic-recording 清单校验：清单每行文字必须原样在原文里；版式行里的动作短语列出来过目。

用法：python check_list.py <原文.txt> <清单.txt> [...更多清单]
  清单里「版式：」开头的那行是版式说明，不要求原样在原文里（它是给模型的指令）。
  版式里描写动作的短语会被拎出来列一遍——程序不判对错，只逼着写的人逐条对原文：
  原文「扛进屋」写成「递给她」就是这样漏的（版式是编的动作，清单那行是对的，脚本没拦）。
  为什么不自动判：版式里的短语本来就不在原文里（「扛在肩」合规，原文写的是「扛进屋」），
  程序分不出「合规的改写」和「编的动作」，只有读过原文的人能分。
  退出码：0 全过；1 有不过的行（只算清单行）。

判法：整行在原文里原样找得到。拼接句（两头各截一点接起来）找不到，会被拦。
"""
import io
import re
import sys

# 常见的动作动词。版式里的「画」「涂」「写」「排」「放」是给模型的指令，不算画面里的动作，不在表里。
VERBS = [
    "扛", "递", "提", "背", "抱", "拿", "推", "拉", "搬", "抬", "举", "接", "扶", "牵", "托",
    "坐", "站", "走", "跑", "爬", "跨", "蹲", "躺", "靠", "跪", "趴", "转", "弯",
    "看", "望", "盯", "听", "说", "问", "答", "指", "教", "学", "笑", "哭",
    "点头", "摇头", "低头", "抬头", "招手", "打招呼", "让开",
    "打开", "翻", "啃", "焊", "刷", "编译", "调试", "分拣", "拍",
]
# 版式里明显的画面指令（模型动作，不是画里人的动作），碰到了直接跳过那一句。
LAYOUT_INSTRUCTIONS = ["画", "涂", "写", "排", "放在", "占", "横排", "居中", "不加", "不画", "不用", "只用", "只给", "接近"]
PHRASE_LEN = 4   # 动词 + 后面三个字


def load(path):
    with io.open(path, "r", encoding="utf-8") as f:
        return "\n".join(ln.strip() for ln in f.read().split("\n") if ln.strip())


def split_clauses(layout):
    """版式行按句读切成短句，去掉开头的「版式：」和标题引用。"""
    body = re.sub(r"^版式：", "", layout)
    body = re.sub(r"「[^」]*」", "", body)   # 去掉清单标题的引用，那里面的字是清单的
    parts = re.split(r"[；;。，,：:（）]", body)
    return [p.strip() for p in parts if p.strip()]


def layout_phrases(layout):
    """返回 [(短句, 动作短语)]。只看描写画里人/物动作的短句，不判原文。"""
    out = []
    for clause in split_clauses(layout):
        if any(k in clause for k in LAYOUT_INSTRUCTIONS):
            continue
        for v in sorted(VERBS, key=len, reverse=True):
            i = clause.find(v)
            if i < 0:
                continue
            out.append((clause, clause[i:i + PHRASE_LEN]))
            break   # 一句只报第一个动词
    return out


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    src = load(sys.argv[1])
    bad = 0
    for lst_path in sys.argv[2:]:
        lst = load(lst_path)
        print("=== %s ===" % lst_path)
        for ln in lst.split("\n"):
            if ln.startswith("版式"):
                print("  [版式] %s..." % ln[3:23])
                items = layout_phrases(ln)
                for clause, phrase in items:
                    print("    [对原文] %-6s ← %s" % (phrase, clause[:36]))
                if items:
                    print("    ↑ %d 个动作短语，程序不判，逐条对原文：原文写了动作的地方照原文，别编" % len(items))
                continue
            ok = ln in src
            print("  [%s] %s" % ("OK  " if ok else "MISS", ln))
            if not ok:
                bad += 1
    print("---")
    print("ALL_OK" if bad == 0 else "HAS_MISS: %d 行" % bad)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
