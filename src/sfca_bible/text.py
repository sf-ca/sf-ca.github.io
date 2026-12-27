"""Words and dates in each language."""

WEEKDAYS = {
    "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    "zh-Hant": ["週一", "週二", "週三", "週四", "週五", "週六", "週日"],
    "zh-Hans": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
}
MONTHS = {
    "en": [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ],
    "zh-Hant": [
        f"{n}月"
        for n in [
            "一",
            "二",
            "三",
            "四",
            "五",
            "六",
            "七",
            "八",
            "九",
            "十",
            "十一",
            "十二",
        ]
    ],
    "zh-Hans": [
        f"{n}月"
        for n in [
            "一",
            "二",
            "三",
            "四",
            "五",
            "六",
            "七",
            "八",
            "九",
            "十",
            "十一",
            "十二",
        ]
    ],
}
NAMES = {"en": "English", "zh-Hant": "繁體", "zh-Hans": "简体"}
TEXT = {
    "en": {
        "church": "San Francisco Church Assembly",
        "reading": "Bible reading",
        "study": "Bible study",
        "today": "Today",
        "print": "Print",
        "subscribe": "Add to calendar",
        "google": "Google Calendar",
        "apple": "Apple Calendar, Outlook",
        "download": "Download .ics file",
    },
    "zh-Hant": {
        "church": "三藩市教會",
        "reading": "讀經",
        "study": "查經",
        "today": "今天",
        "print": "列印",
        "subscribe": "加到日曆",
        "google": "Google 日曆",
        "apple": "Apple 日曆、Outlook",
        "download": "下載 .ics 檔案",
    },
    "zh-Hans": {
        "church": "三藩市教会",
        "reading": "读经",
        "study": "查经",
        "today": "今天",
        "print": "打印",
        "subscribe": "加到日历",
        "google": "Google 日历",
        "apple": "Apple 日历、Outlook",
        "download": "下载 .ics 文件",
    },
}
