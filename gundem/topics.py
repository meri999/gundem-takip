import re
from functools import lru_cache

from .config import KATEGORILER, TOPICS


def tr_lower(s: str) -> str:
    return (s or "").replace("İ", "i").replace("I", "ı").lower()


@lru_cache(maxsize=1)
def _compiled():
    """konu -> (içerme deseni, dışlama deseni)"""
    out = {}
    for topic, kws in TOPICS.items():
        inc = [re.escape(k[1:]) + r"(?!\w)" if k[0] == "=" else re.escape(k) for k in kws if k[0] != "!"]
        exc = [re.escape(k[1:]) for k in kws if k[0] == "!"]
        # sözcük başı denetimi grup dışında: her seçenekte yinelenirse arama çok yavaşlar
        out[topic] = tuple(re.compile(r"(?<!\w)(?:" + "|".join(x) + ")") if x else None for x in (inc, exc))
    return out


def tag(text: str) -> list[str]:
    t = tr_lower(text)
    t2 = t.replace("ı", "i")  # İngilizce metinde noktasız ı sorunu
    metinler = (t,) if t2 == t else (t, t2)
    res = []
    for topic, (inc, exc) in _compiled().items():
        if any(inc.search(x) for x in metinler) and not (exc and any(exc.search(x) for x in metinler)):
            res.append(topic)
    return res


def kategoriler_of(topics: str, en_fazla: int = 2) -> list[str]:
    """Kaydın ince konu etiketlerinden kullanıcıya gösterilecek kategori adları (en çok `en_fazla`)."""
    ks = set((topics or "").split(","))
    return [k for k, v in KATEGORILER.items() if ks & set(v)][:en_fazla]
