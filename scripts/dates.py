"""Recognise standalone, explicit commencement dates only."""

import datetime
import re
from parse import fold, number, numerals, quotations

MONTHS = "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro".split()
CHINESE = re.compile(
    rf"^本(?:法律|行政法規|法令|行政命令|批示|規章)(?:自|於)({numerals})年({numerals})月({numerals})日起?生效。?$"
)
PORTUGUESE = re.compile(
    r"^(?:a presente lei|o presente (?:regulamento administrativo|decreto-lei|despacho|regulamento)|a presente ordem executiva) (?:entra|entrara) em vigor (?:no dia |em )?(\d{1,2})(?:\.?º)? de ([a-z]+) de (\d{4})\.?$"
)


def explicit(blocks, lang):
    result = []
    quoted = set(quotations(blocks))
    for i, t in enumerate(blocks, 1):
        if i in quoted or len(t) > 100:
            continue
        try:
            if lang == "cn" and (m := CHINESE.fullmatch(t)):
                y, mo, d = map(number, m.groups())
            elif lang == "pt" and (m := PORTUGUESE.fullmatch(fold(t))):
                y, mo, d = int(m[3]), MONTHS.index(m[2]) + 1, int(m[1])
            else:
                continue
            result.append((i, datetime.date(y, mo, d).isoformat()))
        except (ValueError, OverflowError):
            continue
    return result
