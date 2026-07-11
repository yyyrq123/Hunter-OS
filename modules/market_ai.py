"""
Hunter AI

市场识别模块
"""


def detect_market():

    """
    第一版

    暂时返回固定结果。

    后面接 Binance API。
    """

    return {

        "trend": "大跌结束",

        "confidence": 80,

        "reason": [

            "最近30天下跌明显",

            "已经连续震荡5天",

            "成交量开始缩小"

        ]

    }