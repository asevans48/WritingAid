"""A small invented reference library for the search's test set (piece X.2).

The reference library (``src/knowledge/knowledge_store.py``) holds
articles the writer downloads (Wikipedia, Britannica) or adds. This one
is twelve short articles written here, about the kinds of thing the
invented harbour story would look up. It lives in a scratch folder given
by the caller: never in ``~/.writer_platform``.

No Qt here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Tuple

INVENTED = "INVENTED TEXT for the search's test set (tests/retrieval)."

#: (title, category, text). Written for this test set; loosely true, never
#: copied from anywhere.
ARTICLES: List[Tuple[str, str, str]] = [
    ("Feudal land tenure", "history",
     "In medieval Europe, under feudal tenure, a king granted estates to great lords, who held them in return for "
     "knights and service. The lords let the land to tenants and villeins, who owed labour, "
     "rent in kind and a share of every harvest. Holding land meant owing loyalty upward."),
    ("Lighthouse keepers", "maritime",
     "A keeper trimmed the wicks, polished the lens and wound the clockwork that turned the "
     "light. In fog the keeper sounded a horn or rang a bell by hand, and logged every ship "
     "that passed the station."),
    ("Salt panning", "trade",
     "Sea salt was made by letting tidal water into shallow clay pans. The sun and wind "
     "evaporated the brine, and workers raked the crystals into heaps to dry before they "
     "were bagged and taxed."),
    ("Tide mills", "engineering",
     "A tide mill trapped the rising tide behind a dam with sluice gates. When the tide "
     "fell, the stored water was released through a channel to turn the waterwheel that "
     "ground the grain."),
    ("Bell founding", "crafts",
     "Church bells were cast in a pit beside the church. The founder built a clay core and "
     "a cope, poured molten bronze between them, and tuned the cooled bell by shaving metal "
     "from its inside."),
    ("Herring fishery", "maritime",
     "The herring fishery peaked in the nineteenth century, when fleets of drifters followed "
     "the shoals down the coast. Women gutted and packed the catch in salt on the quays."),
    ("Coastal smuggling", "history",
     "Smugglers landed brandy, tea and lace on quiet beaches by night. Caves and cellars "
     "hid the cargo from the revenue men, and signals from the cliffs warned the boats away "
     "when the riding officers were near."),
    ("Ferry rights", "law",
     "The right to run a ferry was a franchise granted by the crown or a lord. The holder "
     "could charge a toll for crossing, and no rival boat could carry passengers on the "
     "same stretch of water."),
    ("Apothecaries", "medicine",
     "An apothecary prepared and sold medicines, compounding pills and tinctures from "
     "herbs and minerals. The shop kept leeches in jars and sold spices, sugar and "
     "perfumes as well."),
    ("Nautical charts", "maritime",
     "Before surveys by satellite, sea charts were drawn from soundings taken with a "
     "lead line and from bearings taken by compass between landmarks. Errors were copied "
     "from chart to chart for generations."),
    ("Ice houses", "domestic life",
     "Before refrigerators, great houses kept ice in an ice house: a domed brick pit "
     "insulated with straw. Ice cut from frozen ponds in winter could last until the next "
     "autumn."),
    ("Flood defences", "engineering",
     "Sea walls, groynes and earth banks protected low harbours from storm surges. A "
     "breach in a sea wall during a spring tide could flood a whole town within the hour."),
]


def item_id(title: str) -> str:
    return f"library:{title}"


def store(folder: Path) -> Any:
    """A reference library in ``folder`` holding :data:`ARTICLES`."""
    from src.knowledge.knowledge_store import KnowledgeArticle, KnowledgeStore
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    ks = KnowledgeStore(db_path=folder / "knowledge.db")
    if ks.get_article_count() == 0:
        ks.add_articles_batch([KnowledgeArticle(title=t, content=f"{text}\n\n{INVENTED}",
                                                source="custom", category=cat)
                               for t, cat, text in ARTICLES])
    return ks
