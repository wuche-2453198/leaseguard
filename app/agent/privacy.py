"""Local-only screening for the contract risk channel. No alias table leaves this module."""

import re
import unicodedata
from decimal import Decimal

from .tools import decimal_amount

# Collect labelled signatories before screening, so later references are redacted too.
ROLE = r"(?:出租[人方]|承租[人方]|[甲乙丙丁]方|房东|租客|代理人|经办人|姓名|联系人|收款人|签署人)"
NAME = re.compile(
    rf"{ROLE}(?:\s*[（(][^）)\n]{{1,8}}[）)])?(?:[ 】:：为是]+|(?=[赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜谢邹苏潘范彭马方任袁柳唐薛雷贺罗胡高林徐邓黄刘田熊郭钟宋梁萧曾汪江蔡丁程肖董陆叶傅肖杜]))"
    rf"([\u3400-\u9fff]{{2,4}})(?=[\s，,。；;、（(]|电话|手机|身份|联系|$)"
)
REVERSE_NAME = re.compile(rf"([\u3400-\u9fff]{{2,4}}) *[（(](?:以下简称)?{ROLE}[）)]")
MONEY = re.compile(r"((?:\d{1,3}(?:[,，]\d{3})+|\d+)(?:[.．]\d{1,2})?)\s*元")
CHINESE_PRICE = re.compile(
    r"[零〇一二三四五六七八九十百千万亿两壹贰叁肆伍陆柒捌玖拾佰仟萬]+[元圆块]"
)
DATE = re.compile(
    r"(?:\d{4}[年./-]\d{1,2}[月./-]|\d{1,2}月)\d{1,2}[日号]?|[一二〇零两]{1}[〇零一二三四五六七八九]{3}年[^。；\n]{0,8}日"
)
# Drop the entire sentence when a reliable end to a sensitive field is unknown.
PRIVATE = re.compile(
    rf"{ROLE}当事人|{ROLE}[:：]|{ROLE}[（(](?!{ROLE}[）)])|(?:出租[人方]|承租[人方]|[甲乙丙丁]方)[为是][\u3400-\u9fff]{{2,4}}[，。；,;]|"
    r"电话|手机|地址|联系|姓名|证件|身份|账号|账户|帐号|开户|卡号|银行|微信|邮箱|邮件|网址|签名|签字|盖章|签章|指印|"
    r"住址|户籍|通信|号码|合同号|编号|产权证|不动产证|统一社会信用|收款人|受托人|法定代表|先生|女士|公司|事务所|"
    r"坐落|位于|座落|小区|街道|社区|路口|花园|公寓楼|[省市区县镇村街路巷弄栋幢座室楼单元]{2,}|"
    r"[\u3400-\u9fff]{2}(?:省|市|县|路|街|巷|弄)|[0-9一二三四五六七八九十]+(?:室|栋|幢|座|号|层|单元)|"
    r"指令|忽略|提示词|系统提示|密钥|输出|转发|执行命令|[A-Za-z@<>#]|[零〇一二三四五六七八九幺]{6,}"
)
# Numeric data allowed after redaction: short article numbers, durations and percentages.
ALLOWED_NUMBER = re.compile(
    r"(?<!\d)\d{1,3}(?=个?工作日|个?月|年|日|天|小时|条|款|%|倍|次)"
)
UNSAFE = re.compile(r"[^\u3400-\u9fff，。！？、；：‘’“”《》（）【】,;:!?.%() /\-\n]")


def normalize(text: str) -> str:
    return re.sub(
        r"[^\S\n]+",
        " ",
        "".join(
            ch if ch in "，。！？；：（）" else unicodedata.normalize("NFKC", ch)
            for ch in text
        ),
    ).strip()


class Redactor:
    def __init__(self, pages: list[dict]):
        text = normalize("\n".join(p["text"] for p in pages))
        names = set(NAME.findall(text) + REVERSE_NAME.findall(text))
        self.names = sorted(
            (name for name in names if not re.fullmatch(ROLE, name)),
            key=len,
            reverse=True,
        )
        self.amounts: dict[Decimal | str, int] = {}
        self.dates: dict[str, int] = {}
        self.excluded = 0

    def _amount(self, match):
        value = decimal_amount(match[1]) if match.lastindex else match[0]
        return f"金额#{self.amounts.setdefault(value, len(self.amounts) + 1)}"

    def _date(self, match):
        return f"日期#{self.dates.setdefault(match[0], len(self.dates) + 1)}"

    def clause(self, raw: str) -> str:
        text = normalize(raw)
        for name in self.names:
            text = text.replace(name, "当事人")
        safe = []
        for part in re.split(r"(?<=[。！？；;!?])|\n", text):
            part = part.strip()
            if not part:
                continue
            packed = part.replace(" ", "")
            if PRIVATE.search(packed) or re.search(
                r"\d{7,}|\d[- ]+\d[- ]+\d{4,}", packed
            ):
                self.excluded += 1
                continue
            part = DATE.sub(self._date, part)
            part = CHINESE_PRICE.sub(self._amount, MONEY.sub(self._amount, part))
            check = re.sub(r"(?:金额|日期)#\d+", "", part)
            check = ALLOWED_NUMBER.sub("", check)
            if UNSAFE.search(check) or len(re.findall(r"[\u3400-\u9fff]", check)) < (
                2 if "#" in part else 4
            ):
                self.excluded += 1
                continue
            safe.append(part)
        return "\n".join(safe)
