import os
from flask import Flask, render_template, request

app = Flask(__name__)

# 36 题中文题干（已经替换成量表上的原文）
QUESTIONS = [
    "无论我心情多么的低落，我都不愿意向恋人坦露！",          # 1
    "我担心会被抛弃。",                                        # 2
    "和恋人亲密相处，我感到非常舒服。",                        # 3（反向）
    "我很担心我的恋爱关系。",                                  # 4
    "当恋人开始要跟我亲近时，我会不由自主地想要逃避。",        # 5
    "我担心恋人不会像我关心他（/她）那样地关心我。",           # 6
    "当恋人希望跟我非常亲近时，我会觉得不自在。",              # 7
    "我有点担心会失去恋人。",                                  # 8
    "我觉得对恋人开诚布公，让我感到不舒服。",                  # 9
    "我常常希望恋人对我的感情和我对她（/他）的感情一样强烈。",  # 10
    "我想与恋人亲近，但我又总是会退缩不前。",                  # 11
    "我常常想与恋人形影不离，但有时这样会把她（/他）吓跑。",  # 12
    "当恋人跟我过分亲密的时候，我会感到内心紧张。",            # 13
    "我害怕一个人独处。",                                      # 14
    "我愿意把我内心的想法和感受告诉恋人，我觉得这让我感到很舒服。",# 15（反向）
    "我想跟恋人非常亲密的愿望，有时会把恋人吓跑。",            # 16
    "我试图避免与恋人太过于亲近。",                            # 17
    "我需要我的恋人一再地保证他/她是爱我的，这样我才感到心安。",# 18
    "我觉得我与恋人亲近是比较容易的。",                        # 19（反向）
    "我觉得自己有时会要求（强迫）恋人对我表示出更多的情感和安心。",# 20
    "我发现让我依赖恋人，是一件困难的事情。",                  # 21
    "我并不一直常常担心被恋人抛弃。",                          # 22（反向）
    "我不喜欢跟恋人太过于亲近。",                              # 23
    "如果我无法得到恋人的注意和关心，我会心烦意乱或者生气。",  # 24
    "我跟恋人无话不谈。",                                      # 25（反向）
    "我发现恋人并不愿意像我亲近她（/他）那样来亲近我。",        # 26
    "我经常与恋人讨论我所遇到的问题和我的担忧。",              # 27（反向）
    "如果我没有恋人的话，我会感到有点焦虑和不安。",            # 28
    "我觉得依赖恋人是很自在的事情。",                          # 29（反向）
    "如果恋人不能够按我所希望的那样在我身边时，我会感到受挫。",# 30
    "我并不在意从恋人那里寻求安慰、建议，得到帮助。",          # 31（反向）
    "如果在我需要的时候，恋人却不在我身边，我会感到沮丧、难过。",# 32
    "在需要的时候，我向恋人求助，是很有用的。",                # 33（反向）
    "当恋人不赞同我时，我会自我怀疑自己是不是太差劲了。",      # 34
    "我会在很多事情上向恋人求助，包括寻求安慰和得到承诺。",    # 35（反向）
    "当恋人不花时间和我在一起时，我会感到怨恨。"              # 36
]

# 需要反向计分的题号（与原 R 代码保持一致）
REVERSE_ITEMS = {3, 15, 19, 22, 25, 27, 29, 31, 33, 35}


def compute_scores(raw_answers):
    """
    raw_answers: 长度 36 的整数列表（1~7）
    返回：A, B, M1..M4 以及最高类型标签
    """
    if len(raw_answers) != 36:
        raise ValueError("必须填完 36 题。")

    # 复制并做反向计分
    score = raw_answers[:]
    for idx in REVERSE_ITEMS:
        i = idx - 1  # 1-based -> 0-based
        score[i] = 8 - score[i]   # 1↔7, 2↔6, 3↔5, 4 不变

    # 回避（奇数题），焦虑（偶数题）
    avoid_items = [score[i] for i in range(0, 36, 2)]  # 1,3,...,35
    anx_items   = [score[i] for i in range(1, 36, 2)]  # 2,4,...,36

    A = sum(avoid_items) / len(avoid_items)   # 回避维度
    B = sum(anx_items)   / len(anx_items)     # 焦虑维度

    # Fisher 判别公式：四种依恋类型得分（单位：线性指数）
    M1 = A * 3.2893296 + B * 5.4725318 - 11.5307833  # 安全型
    M2 = A * 7.2371075 + B * 8.1776448 - 32.3553266  # 恐惧型（高回避、高焦虑）
    M3 = A * 3.9246754 + B * 9.7102446 - 28.4573220  # 专注/痴迷型（低回避、高焦虑）
    M4 = A * 7.3654621 + B * 4.9392039 - 22.2281088  # 冷漠/回避型（高回避、低焦虑）

    scores = {
        "A_avoid": A,
        "B_anx": B,
        "M1_secure": M1,
        "M2_fearful": M2,
        "M3_preoccupied": M3,
        "M4_dismissing": M4,
    }

    # 找出最高得分对应的类型
    type_labels = {
        "M1_secure": "安全型（低回避，低焦虑）",
        "M2_fearful": "恐惧型（高回避，高焦虑）",
        "M3_preoccupied": "专注/焦虑型（低回避，高焦虑）",
        "M4_dismissing": "冷漠/回避型（高回避，低焦虑）",
    }
    best_key = max(
        ["M1_secure", "M2_fearful", "M3_preoccupied", "M4_dismissing"],
        key=lambda k: scores[k],
    )
    best_type = type_labels[best_key]

    return scores, best_type


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None

    if request.method == "POST":
        try:
            raw_answers = []
            for i in range(1, 37):
                val = request.form.get(f"q{i}")
                if val is None or val == "":
                    raise ValueError("有题目未作答，请全部选择后再提交。")
                raw_answers.append(int(val))

            scores, best_type = compute_scores(raw_answers)

            # 准备雷达图数据
            radar_labels = [
                "回避得分 A",
                "焦虑得分 B",
                "安全型 M1",
                "恐惧型 M2",
                "专注/焦虑型 M3",
                "冷漠/回避型 M4",
            ]
            radar_values = [
                round(scores["A_avoid"], 2),
                round(scores["B_anx"], 2),
                round(scores["M1_secure"], 2),
                round(scores["M2_fearful"], 2),
                round(scores["M3_preoccupied"], 2),
                round(scores["M4_dismissing"], 2),
            ]

            result = {
                "scores": scores,
                "best_type": best_type,
                "radar_labels": radar_labels,
                "radar_values": radar_values,
            }
        except Exception as e:
            error = str(e)

    return render_template(
        "index.html",
        questions=QUESTIONS,
        error=error,
        result=result,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port, debug=False)
