from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from app.services.deps_pre_a1_sentences_seed import DEPS_PRE_A1_SENTENCES_POOL

"""
DEPS Pre-A1 icin sifir hatali deterministik hibrit cumle ureticisi.
Katman 1: El yapimi 350 altin cekirdek cumle (DEPS_PRE_A1_SENTENCES_POOL)
Katman 2: Acik morfolojik ve anlamsal sozluklerle uretilen dogal cumleler

Not: Hicbir Turkce ek veya Ingilizce artikel tahminle uretilmez; her sozcugun
tekil/cogul, belirtili/belirtisiz, yonelme, iyelik ve etiket kurallari acik tanimlidir.
"""


@dataclass(frozen=True)
class NounEntry:
    en: str
    en_indef: str
    en_def: str
    en_pl: Optional[str]
    countable: bool
    key_word: str
    tr_nom: str
    tr_indef: str
    tr_acc: str
    tr_dat_indef: str
    tr_bare_dat: str
    tr_my: str
    tr_my_acc: str
    tr_your: str
    tr_your_acc: str
    tr_num_stem: Optional[str]
    tags: frozenset[str]


@dataclass(frozen=True)
class HumanAdjEntry:
    en: str
    key_word: str
    tr_1sg: str
    tr_2sg: str
    tr_3sg: str
    tr_1pl: str
    tr_3pl: str
    tr_neg_stem: str
    tr_q_2sg: str
    tr_q_3pl: str


@dataclass(frozen=True)
class ObjAdjEntry:
    en: str
    en_art: str
    key_word: str
    tr: str
    allowed_tags: frozenset[str]
    gradable: bool = True


@dataclass(frozen=True)
class PersonEntry:
    en: str
    key_word: str
    tr_nom: str
    tr_acc: str
    tr_dat: str
    tr_with: str
    can_work: bool = False
    can_study: bool = False
    can_3sg_verb: bool = True


@dataclass(frozen=True)
class PlaceEntry:
    en_nom: str
    to_en: str
    at_en: str
    from_en: str
    key_word: str
    tr_nom: str
    tr_to: str
    tr_at: str
    tr_from: str
    can_go: bool = True
    can_walk: bool = True
    can_stay: bool = True
    can_live: bool = False
    can_near: bool = True


NOUNS: tuple[NounEntry, ...] = (
    NounEntry(
        en="water", en_indef="water", en_def="the water", en_pl=None, countable=False, key_word="water",
        tr_nom="su", tr_indef="su", tr_acc="suyu", tr_dat_indef="suya", tr_bare_dat="suya",
        tr_my="suyum", tr_my_acc="suyumu", tr_your="suyun", tr_your_acc="suyunu", tr_num_stem=None,
        tags=frozenset({"DRINK", "DRINK_COLD", "BUYABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="food", en_indef="food", en_def="the food", en_pl=None, countable=False, key_word="food",
        tr_nom="yiyecek", tr_indef="yiyecek", tr_acc="yiyeceği", tr_dat_indef="yiyeceğe", tr_bare_dat="yiyeceğe",
        tr_my="yiyeceğim", tr_my_acc="yiyeceğimi", tr_your="yiyeceğin", tr_your_acc="yiyeceğini", tr_num_stem=None,
        tags=frozenset({"FOOD_EAT", "TEMP_HOT", "TEMP_COLD", "BUYABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="tea", en_indef="tea", en_def="the tea", en_pl=None, countable=False, key_word="tea",
        tr_nom="çay", tr_indef="çay", tr_acc="çayı", tr_dat_indef="çaya", tr_bare_dat="çaya",
        tr_my="çayım", tr_my_acc="çayımı", tr_your="çayın", tr_your_acc="çayını", tr_num_stem=None,
        tags=frozenset({"DRINK", "DRINK_HOT", "DRINK_COLD", "BUYABLE"}),
    ),
    NounEntry(
        en="coffee", en_indef="coffee", en_def="the coffee", en_pl=None, countable=False, key_word="coffee",
        tr_nom="kahve", tr_indef="kahve", tr_acc="kahveyi", tr_dat_indef="kahveye", tr_bare_dat="kahveye",
        tr_my="kahvem", tr_my_acc="kahvemi", tr_your="kahven", tr_your_acc="kahveni", tr_num_stem=None,
        tags=frozenset({"DRINK", "DRINK_HOT", "DRINK_COLD", "BUYABLE"}),
    ),
    NounEntry(
        en="milk", en_indef="milk", en_def="the milk", en_pl=None, countable=False, key_word="milk",
        tr_nom="süt", tr_indef="süt", tr_acc="sütü", tr_dat_indef="süte", tr_bare_dat="süte",
        tr_my="sütüm", tr_my_acc="sütümü", tr_your="sütün", tr_your_acc="sütünü", tr_num_stem=None,
        tags=frozenset({"DRINK", "DRINK_HOT", "DRINK_COLD", "BUYABLE"}),
    ),
    NounEntry(
        en="juice", en_indef="juice", en_def="the juice", en_pl=None, countable=False, key_word="juice",
        tr_nom="meyve suyu", tr_indef="meyve suyu", tr_acc="meyve suyunu", tr_dat_indef="meyve suyuna", tr_bare_dat="meyve suyuna",
        tr_my="meyve suyum", tr_my_acc="meyve suyumu", tr_your="meyve suyun", tr_your_acc="meyve suyunu", tr_num_stem=None,
        tags=frozenset({"DRINK", "DRINK_COLD", "BUYABLE"}),
    ),
    NounEntry(
        en="bread", en_indef="bread", en_def="the bread", en_pl=None, countable=False, key_word="bread",
        tr_nom="ekmek", tr_indef="ekmek", tr_acc="ekmeği", tr_dat_indef="ekmeğe", tr_bare_dat="ekmeğe",
        tr_my="ekmeğim", tr_my_acc="ekmeğimi", tr_your="ekmeğin", tr_your_acc="ekmeğini", tr_num_stem=None,
        tags=frozenset({"FOOD_EAT", "BUYABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="cheese", en_indef="cheese", en_def="the cheese", en_pl=None, countable=False, key_word="cheese",
        tr_nom="peynir", tr_indef="peynir", tr_acc="peyniri", tr_dat_indef="peynire", tr_bare_dat="peynire",
        tr_my="peynirim", tr_my_acc="peynirimi", tr_your="peynirin", tr_your_acc="peynirini", tr_num_stem=None,
        tags=frozenset({"FOOD_EAT", "BUYABLE"}),
    ),
    NounEntry(
        en="meat", en_indef="meat", en_def="the meat", en_pl=None, countable=False, key_word="meat",
        tr_nom="et", tr_indef="et", tr_acc="eti", tr_dat_indef="ete", tr_bare_dat="ete",
        tr_my="etim", tr_my_acc="etimi", tr_your="etin", tr_your_acc="etini", tr_num_stem=None,
        tags=frozenset({"FOOD_EAT", "BUYABLE"}),
    ),
    NounEntry(
        en="chicken", en_indef="chicken", en_def="the chicken", en_pl=None, countable=False, key_word="chicken",
        tr_nom="tavuk", tr_indef="tavuk", tr_acc="tavuğu", tr_dat_indef="tavuğa", tr_bare_dat="tavuğa",
        tr_my="tavuğum", tr_my_acc="tavuğumu", tr_your="tavuğun", tr_your_acc="tavuğunu", tr_num_stem=None,
        tags=frozenset({"FOOD_EAT", "BUYABLE"}),
    ),
    NounEntry(
        en="fish", en_indef="fish", en_def="the fish", en_pl=None, countable=False, key_word="fish",
        tr_nom="balık", tr_indef="balık", tr_acc="balığı", tr_dat_indef="balığa", tr_bare_dat="balığa",
        tr_my="balığım", tr_my_acc="balığımı", tr_your="balığın", tr_your_acc="balığını", tr_num_stem=None,
        tags=frozenset({"FOOD_EAT", "BUYABLE"}),
    ),
    NounEntry(
        en="rice", en_indef="rice", en_def="the rice", en_pl=None, countable=False, key_word="rice",
        tr_nom="pilav", tr_indef="pilav", tr_acc="pilavı", tr_dat_indef="pilava", tr_bare_dat="pilava",
        tr_my="pilavım", tr_my_acc="pilavımı", tr_your="pilavın", tr_your_acc="pilavını", tr_num_stem=None,
        tags=frozenset({"FOOD_EAT", "TEMP_HOT", "BUYABLE"}),
    ),
    NounEntry(
        en="soup", en_indef="soup", en_def="the soup", en_pl=None, countable=False, key_word="soup",
        tr_nom="çorba", tr_indef="çorba", tr_acc="çorbayı", tr_dat_indef="çorbaya", tr_bare_dat="çorbaya",
        tr_my="çorbam", tr_my_acc="çorbamı", tr_your="çorban", tr_your_acc="çorbanı", tr_num_stem=None,
        tags=frozenset({"SOUP", "TEMP_HOT", "TEMP_COLD"}),
    ),
    NounEntry(
        en="fruit", en_indef="fruit", en_def="the fruit", en_pl=None, countable=False, key_word="fruit",
        tr_nom="meyve", tr_indef="meyve", tr_acc="meyveyi", tr_dat_indef="meyveye", tr_bare_dat="meyveye",
        tr_my="meyvem", tr_my_acc="meyvemi", tr_your="meyven", tr_your_acc="meyveni", tr_num_stem=None,
        tags=frozenset({"FOOD_EAT", "BUYABLE", "WASHABLE"}),
    ),
    NounEntry(
        en="sugar", en_indef="sugar", en_def="the sugar", en_pl=None, countable=False, key_word="sugar",
        tr_nom="şeker", tr_indef="şeker", tr_acc="şekeri", tr_dat_indef="şekere", tr_bare_dat="şekere",
        tr_my="şekerim", tr_my_acc="şekerimi", tr_your="şekerin", tr_your_acc="şekerini", tr_num_stem=None,
        tags=frozenset({"BUYABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="salt", en_indef="salt", en_def="the salt", en_pl=None, countable=False, key_word="salt",
        tr_nom="tuz", tr_indef="tuz", tr_acc="tuzu", tr_dat_indef="tuza", tr_bare_dat="tuza",
        tr_my="tuzum", tr_my_acc="tuzumu", tr_your="tuzun", tr_your_acc="tuzunu", tr_num_stem=None,
        tags=frozenset({"BUYABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="apple", en_indef="an apple", en_def="the apple", en_pl="apples", countable=True, key_word="apple",
        tr_nom="elma", tr_indef="bir elma", tr_acc="elmayı", tr_dat_indef="bir elmaya", tr_bare_dat="elmaya",
        tr_my="elmam", tr_my_acc="elmamı", tr_your="elman", tr_your_acc="elmanı", tr_num_stem="elma",
        tags=frozenset({"FOOD_EAT", "BUYABLE", "WASHABLE", "SIZEABLE", "PUT_TABLE", "PUT_BAG"}),
    ),
    NounEntry(
        en="banana", en_indef="a banana", en_def="the banana", en_pl="bananas", countable=True, key_word="banana",
        tr_nom="muz", tr_indef="bir muz", tr_acc="muzu", tr_dat_indef="bir muza", tr_bare_dat="muza",
        tr_my="muzum", tr_my_acc="muzumu", tr_your="muzun", tr_your_acc="muzunu", tr_num_stem="muz",
        tags=frozenset({"FOOD_EAT", "BUYABLE", "SIZEABLE", "PUT_TABLE", "PUT_BAG"}),
    ),
    NounEntry(
        en="orange", en_indef="an orange", en_def="the orange", en_pl="oranges", countable=True, key_word="orange",
        tr_nom="portakal", tr_indef="bir portakal", tr_acc="portakalı", tr_dat_indef="bir portakala", tr_bare_dat="portakala",
        tr_my="portakalım", tr_my_acc="portakalımı", tr_your="portakalın", tr_your_acc="portakalını", tr_num_stem="portakal",
        tags=frozenset({"FOOD_EAT", "BUYABLE", "WASHABLE", "SIZEABLE", "PUT_TABLE", "PUT_BAG"}),
    ),
    NounEntry(
        en="egg", en_indef="an egg", en_def="the egg", en_pl="eggs", countable=True, key_word="egg",
        tr_nom="yumurta", tr_indef="bir yumurta", tr_acc="yumurtayı", tr_dat_indef="bir yumurtaya", tr_bare_dat="yumurtaya",
        tr_my="yumurtam", tr_my_acc="yumurtamı", tr_your="yumurtan", tr_your_acc="yumurtanı", tr_num_stem="yumurta",
        tags=frozenset({"FOOD_EAT", "BUYABLE", "SIZEABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="book", en_indef="a book", en_def="the book", en_pl="books", countable=True, key_word="book",
        tr_nom="kitap", tr_indef="bir kitap", tr_acc="kitabı", tr_dat_indef="bir kitaba", tr_bare_dat="kitaba",
        tr_my="kitabım", tr_my_acc="kitabımı", tr_your="kitabın", tr_your_acc="kitabını", tr_num_stem="kitap",
        tags=frozenset({"SCHOOL_ITEM", "CARRYABLE", "READABLE", "BUYABLE", "COLORABLE", "SIZEABLE", "AGEABLE", "PUT_TABLE", "PUT_DESK", "PUT_BAG"}),
    ),
    NounEntry(
        en="notebook", en_indef="a notebook", en_def="the notebook", en_pl="notebooks", countable=True, key_word="notebook",
        tr_nom="defter", tr_indef="bir defter", tr_acc="defteri", tr_dat_indef="bir deftere", tr_bare_dat="deftere",
        tr_my="defterim", tr_my_acc="defterimi", tr_your="defterin", tr_your_acc="defterini", tr_num_stem="defter",
        tags=frozenset({"SCHOOL_ITEM", "CARRYABLE", "BUYABLE", "COLORABLE", "SIZEABLE", "AGEABLE", "PUT_TABLE", "PUT_DESK", "PUT_BAG"}),
    ),
    NounEntry(
        en="pen", en_indef="a pen", en_def="the pen", en_pl="pens", countable=True, key_word="pen",
        tr_nom="tükenmez kalem", tr_indef="bir tükenmez kalem", tr_acc="tükenmez kalemi", tr_dat_indef="bir tükenmez kaleme", tr_bare_dat="tükenmez kaleme",
        tr_my="tükenmez kalemim", tr_my_acc="tükenmez kalemimi", tr_your="tükenmez kalemin", tr_your_acc="tükenmez kalemini", tr_num_stem="tükenmez kalem",
        tags=frozenset({"SCHOOL_ITEM", "CARRYABLE", "USABLE", "BUYABLE", "COLORABLE", "AGEABLE", "PUT_TABLE", "PUT_DESK", "PUT_BAG"}),
    ),
    NounEntry(
        en="pencil", en_indef="a pencil", en_def="the pencil", en_pl="pencils", countable=True, key_word="pencil",
        tr_nom="kurşun kalem", tr_indef="bir kurşun kalem", tr_acc="kurşun kalemi", tr_dat_indef="bir kurşun kaleme", tr_bare_dat="kurşun kaleme",
        tr_my="kurşun kalemim", tr_my_acc="kurşun kalemimi", tr_your="kurşun kalemin", tr_your_acc="kurşun kalemini", tr_num_stem="kurşun kalem",
        tags=frozenset({"SCHOOL_ITEM", "CARRYABLE", "USABLE", "BUYABLE", "COLORABLE", "LENGTHABLE", "PUT_TABLE", "PUT_DESK", "PUT_BAG"}),
    ),
    NounEntry(
        en="eraser", en_indef="an eraser", en_def="the eraser", en_pl="erasers", countable=True, key_word="eraser",
        tr_nom="silgi", tr_indef="bir silgi", tr_acc="silgiyi", tr_dat_indef="bir silgiye", tr_bare_dat="silgiye",
        tr_my="silgim", tr_my_acc="silgimi", tr_your="silgin", tr_your_acc="silgini", tr_num_stem="silgi",
        tags=frozenset({"SCHOOL_ITEM", "CARRYABLE", "USABLE", "BUYABLE", "COLORABLE", "SIZEABLE", "PUT_DESK", "PUT_BAG"}),
    ),
    NounEntry(
        en="ruler", en_indef="a ruler", en_def="the ruler", en_pl="rulers", countable=True, key_word="ruler",
        tr_nom="cetvel", tr_indef="bir cetvel", tr_acc="cetveli", tr_dat_indef="bir cetvele", tr_bare_dat="cetvele",
        tr_my="cetvelim", tr_my_acc="cetvelimi", tr_your="cetvelin", tr_your_acc="cetvelini", tr_num_stem="cetvel",
        tags=frozenset({"SCHOOL_ITEM", "CARRYABLE", "USABLE", "BUYABLE", "COLORABLE", "LENGTHABLE", "PUT_DESK", "PUT_BAG"}),
    ),
    NounEntry(
        en="paper", en_indef="paper", en_def="the paper", en_pl=None, countable=False, key_word="paper",
        tr_nom="kağıt", tr_indef="kağıt", tr_acc="kağıdı", tr_dat_indef="kağıda", tr_bare_dat="kağıda",
        tr_my="kağıdım", tr_my_acc="kağıdımı", tr_your="kağıdın", tr_your_acc="kağıdını", tr_num_stem=None,
        tags=frozenset({"SCHOOL_ITEM", "USABLE", "BUYABLE", "CLEANABLE", "PUT_TABLE", "PUT_DESK"}),
    ),
    NounEntry(
        en="bag", en_indef="a bag", en_def="the bag", en_pl="bags", countable=True, key_word="bag",
        tr_nom="çanta", tr_indef="bir çanta", tr_acc="çantayı", tr_dat_indef="bir çantaya", tr_bare_dat="çantaya",
        tr_my="çantam", tr_my_acc="çantamı", tr_your="çantan", tr_your_acc="çantanı", tr_num_stem="çanta",
        tags=frozenset({"CARRYABLE", "BUYABLE", "COLORABLE", "SIZEABLE", "AGEABLE", "CLEANABLE", "PUT_TABLE", "PUT_CHAIR"}),
    ),
    NounEntry(
        en="box", en_indef="a box", en_def="the box", en_pl="boxes", countable=True, key_word="box",
        tr_nom="kutu", tr_indef="bir kutu", tr_acc="kutuyu", tr_dat_indef="bir kutuya", tr_bare_dat="kutuya",
        tr_my="kutum", tr_my_acc="kutumu", tr_your="kutun", tr_your_acc="kutunu", tr_num_stem="kutu",
        tags=frozenset({"CARRYABLE", "OPENABLE", "COLORABLE", "SIZEABLE", "CLEANABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="plate", en_indef="a plate", en_def="the plate", en_pl="plates", countable=True, key_word="plate",
        tr_nom="tabak", tr_indef="bir tabak", tr_acc="tabağı", tr_dat_indef="bir tabağa", tr_bare_dat="tabağa",
        tr_my="tabağım", tr_my_acc="tabağımı", tr_your="tabağın", tr_your_acc="tabağını", tr_num_stem="tabak",
        tags=frozenset({"KITCHEN_ITEM", "WASHABLE", "BUYABLE", "COLORABLE", "SIZEABLE", "CLEANABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="cup", en_indef="a cup", en_def="the cup", en_pl="cups", countable=True, key_word="cup",
        tr_nom="fincan", tr_indef="bir fincan", tr_acc="fincanı", tr_dat_indef="bir fincana", tr_bare_dat="fincana",
        tr_my="fincanım", tr_my_acc="fincanımı", tr_your="fincanın", tr_your_acc="fincanını", tr_num_stem="fincan",
        tags=frozenset({"KITCHEN_ITEM", "WASHABLE", "BUYABLE", "COLORABLE", "SIZEABLE", "CLEANABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="glass", en_indef="a glass", en_def="the glass", en_pl="glasses", countable=True, key_word="glass",
        tr_nom="bardak", tr_indef="bir bardak", tr_acc="bardağı", tr_dat_indef="bir bardağa", tr_bare_dat="bardağa",
        tr_my="bardağım", tr_my_acc="bardağımı", tr_your="bardağın", tr_your_acc="bardağını", tr_num_stem="bardak",
        tags=frozenset({"KITCHEN_ITEM", "WASHABLE", "BUYABLE", "SIZEABLE", "CLEANABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="spoon", en_indef="a spoon", en_def="the spoon", en_pl="spoons", countable=True, key_word="spoon",
        tr_nom="kaşık", tr_indef="bir kaşık", tr_acc="kaşığı", tr_dat_indef="bir kaşığa", tr_bare_dat="kaşığa",
        tr_my="kaşığım", tr_my_acc="kaşığımı", tr_your="kaşığın", tr_your_acc="kaşığını", tr_num_stem="kaşık",
        tags=frozenset({"KITCHEN_ITEM", "USABLE", "WASHABLE", "BUYABLE", "CLEANABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="fork", en_indef="a fork", en_def="the fork", en_pl="forks", countable=True, key_word="fork",
        tr_nom="çatal", tr_indef="bir çatal", tr_acc="çatalı", tr_dat_indef="bir çatala", tr_bare_dat="çatala",
        tr_my="çatalım", tr_my_acc="çatalımı", tr_your="çatalın", tr_your_acc="çatalını", tr_num_stem="çatal",
        tags=frozenset({"KITCHEN_ITEM", "USABLE", "WASHABLE", "BUYABLE", "CLEANABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="knife", en_indef="a knife", en_def="the knife", en_pl="knives", countable=True, key_word="knife",
        tr_nom="bıçak", tr_indef="bir bıçak", tr_acc="bıçağı", tr_dat_indef="bir bıçağa", tr_bare_dat="bıçağa",
        tr_my="bıçağım", tr_my_acc="bıçağımı", tr_your="bıçağın", tr_your_acc="bıçağını", tr_num_stem="bıçak",
        tags=frozenset({"KITCHEN_ITEM", "USABLE", "WASHABLE", "BUYABLE", "CLEANABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="phone", en_indef="a phone", en_def="the phone", en_pl="phones", countable=True, key_word="phone",
        tr_nom="telefon", tr_indef="bir telefon", tr_acc="telefonu", tr_dat_indef="bir telefona", tr_bare_dat="telefona",
        tr_my="telefonum", tr_my_acc="telefonumu", tr_your="telefonun", tr_your_acc="telefonunu", tr_num_stem="telefon",
        tags=frozenset({"ELECTRONIC", "CARRYABLE", "USABLE", "BUYABLE", "COLORABLE", "AGEABLE", "PUT_TABLE", "PUT_DESK", "PUT_BAG"}),
    ),
    NounEntry(
        en="computer", en_indef="a computer", en_def="the computer", en_pl="computers", countable=True, key_word="computer",
        tr_nom="bilgisayar", tr_indef="bir bilgisayar", tr_acc="bilgisayarı", tr_dat_indef="bir bilgisayara", tr_bare_dat="bilgisayara",
        tr_my="bilgisayarım", tr_my_acc="bilgisayarımı", tr_your="bilgisayarın", tr_your_acc="bilgisayarını", tr_num_stem="bilgisayar",
        tags=frozenset({"ELECTRONIC", "USABLE", "BUYABLE", "AGEABLE", "PUT_DESK"}),
    ),
    NounEntry(
        en="watch", en_indef="a watch", en_def="the watch", en_pl="watches", countable=True, key_word="watch",
        tr_nom="kol saati", tr_indef="bir kol saati", tr_acc="kol saatini", tr_dat_indef="bir kol saatine", tr_bare_dat="kol saatine",
        tr_my="kol saatim", tr_my_acc="kol saatimi", tr_your="kol saatin", tr_your_acc="kol saatini", tr_num_stem="kol saati",
        tags=frozenset({"CARRYABLE", "BUYABLE", "COLORABLE", "AGEABLE", "PUT_TABLE"}),
    ),
    NounEntry(
        en="soap", en_indef="soap", en_def="the soap", en_pl=None, countable=False, key_word="soap",
        tr_nom="sabun", tr_indef="sabun", tr_acc="sabunu", tr_dat_indef="sabuna", tr_bare_dat="sabuna",
        tr_my="sabunum", tr_my_acc="sabunumu", tr_your="sabunun", tr_your_acc="sabununu", tr_num_stem=None,
        tags=frozenset({"USABLE", "BUYABLE"}),
    ),
    NounEntry(
        en="towel", en_indef="a towel", en_def="the towel", en_pl="towels", countable=True, key_word="towel",
        tr_nom="havlu", tr_indef="bir havlu", tr_acc="havluyu", tr_dat_indef="bir havluya", tr_bare_dat="havluya",
        tr_my="havlum", tr_my_acc="havlumu", tr_your="havlun", tr_your_acc="havlunu", tr_num_stem="havlu",
        tags=frozenset({"WASHABLE", "BUYABLE", "COLORABLE", "CLEANABLE", "AGEABLE", "PUT_CHAIR"}),
    ),
    NounEntry(
        en="table", en_indef="a table", en_def="the table", en_pl="tables", countable=True, key_word="table",
        tr_nom="masa", tr_indef="bir masa", tr_acc="masayı", tr_dat_indef="bir masaya", tr_bare_dat="masaya",
        tr_my="masam", tr_my_acc="masamı", tr_your="masan", tr_your_acc="masanı", tr_num_stem="masa",
        tags=frozenset({"FURNITURE", "SIZEABLE", "CLEANABLE", "AGEABLE"}),
    ),
    NounEntry(
        en="chair", en_indef="a chair", en_def="the chair", en_pl="chairs", countable=True, key_word="chair",
        tr_nom="sandalye", tr_indef="bir sandalye", tr_acc="sandalyeyi", tr_dat_indef="bir sandalyeye", tr_bare_dat="sandalyeye",
        tr_my="sandalyem", tr_my_acc="sandalyemi", tr_your="sandalyen", tr_your_acc="sandalyeni", tr_num_stem="sandalye",
        tags=frozenset({"FURNITURE", "COLORABLE", "SIZEABLE", "CLEANABLE", "AGEABLE"}),
    ),
    NounEntry(
        en="desk", en_indef="a desk", en_def="the desk", en_pl="desks", countable=True, key_word="desk",
        tr_nom="sıra", tr_indef="bir sıra", tr_acc="sırayı", tr_dat_indef="bir sıraya", tr_bare_dat="sıraya",
        tr_my="sıram", tr_my_acc="sıramı", tr_your="sıran", tr_your_acc="sıranı", tr_num_stem="sıra",
        tags=frozenset({"FURNITURE", "CLEANABLE", "AGEABLE"}),
    ),
    NounEntry(
        en="bed", en_indef="a bed", en_def="the bed", en_pl="beds", countable=True, key_word="bed",
        tr_nom="yatak", tr_indef="bir yatak", tr_acc="yatağı", tr_dat_indef="bir yatağa", tr_bare_dat="yatağa",
        tr_my="yatağım", tr_my_acc="yatağımı", tr_your="yatağın", tr_your_acc="yatağını", tr_num_stem="yatak",
        tags=frozenset({"FURNITURE", "SIZEABLE", "CLEANABLE", "AGEABLE"}),
    ),
    NounEntry(
        en="door", en_indef="a door", en_def="the door", en_pl="doors", countable=True, key_word="door",
        tr_nom="kapı", tr_indef="bir kapı", tr_acc="kapıyı", tr_dat_indef="bir kapıya", tr_bare_dat="kapıya",
        tr_my="kapım", tr_my_acc="kapımı", tr_your="kapın", tr_your_acc="kapını", tr_num_stem="kapı",
        tags=frozenset({"OPENABLE", "COLORABLE", "SIZEABLE", "CLEANABLE", "AGEABLE"}),
    ),
    NounEntry(
        en="window", en_indef="a window", en_def="the window", en_pl="windows", countable=True, key_word="window",
        tr_nom="pencere", tr_indef="bir pencere", tr_acc="pencereyi", tr_dat_indef="bir pencereye", tr_bare_dat="pencereye",
        tr_my="pencerem", tr_my_acc="penceremi", tr_your="penceren", tr_your_acc="pencereni", tr_num_stem="pencere",
        tags=frozenset({"OPENABLE", "SIZEABLE", "CLEANABLE"}),
    ),
    NounEntry(
        en="house", en_indef="a house", en_def="the house", en_pl="houses", countable=True, key_word="house",
        tr_nom="ev", tr_indef="bir ev", tr_acc="evi", tr_dat_indef="bir eve", tr_bare_dat="eve",
        tr_my="evim", tr_my_acc="evimi", tr_your="evin", tr_your_acc="evini", tr_num_stem="ev",
        tags=frozenset({"SIZEABLE", "CLEANABLE", "AGEABLE"}),
    ),
    NounEntry(
        en="room", en_indef="a room", en_def="the room", en_pl="rooms", countable=True, key_word="room",
        tr_nom="oda", tr_indef="bir oda", tr_acc="odayı", tr_dat_indef="bir odaya", tr_bare_dat="odaya",
        tr_my="odam", tr_my_acc="odamı", tr_your="odan", tr_your_acc="odanı", tr_num_stem="oda",
        tags=frozenset({"SIZEABLE", "CLEANABLE"}),
    ),
    NounEntry(
        en="car", en_indef="a car", en_def="the car", en_pl="cars", countable=True, key_word="car",
        tr_nom="araba", tr_indef="bir araba", tr_acc="arabayı", tr_dat_indef="bir arabaya", tr_bare_dat="arabaya",
        tr_my="arabam", tr_my_acc="arabamı", tr_your="araban", tr_your_acc="arabanı", tr_num_stem="araba",
        tags=frozenset({"VEHICLE", "WASHABLE", "BUYABLE", "COLORABLE", "SIZEABLE", "CLEANABLE", "AGEABLE"}),
    ),
    NounEntry(
        en="bus", en_indef="a bus", en_def="the bus", en_pl="buses", countable=True, key_word="bus",
        tr_nom="otobüs", tr_indef="bir otobüs", tr_acc="otobüsü", tr_dat_indef="bir otobüse", tr_bare_dat="otobüse",
        tr_my="otobüsüm", tr_my_acc="otobüsümü", tr_your="otobüsün", tr_your_acc="otobüsünü", tr_num_stem="otobüs",
        tags=frozenset({"VEHICLE", "COLORABLE", "SIZEABLE", "CLEANABLE", "AGEABLE", "PUBLIC_OBJ"}),
    ),
    NounEntry(
        en="road", en_indef="a road", en_def="the road", en_pl="roads", countable=True, key_word="road",
        tr_nom="yol", tr_indef="bir yol", tr_acc="yolu", tr_dat_indef="bir yola", tr_bare_dat="yola",
        tr_my="yolum", tr_my_acc="yolumu", tr_your="yolun", tr_your_acc="yolunu", tr_num_stem="yol",
        tags=frozenset({"LENGTHABLE", "CLEANABLE", "PUBLIC_OBJ"}),
    ),
    NounEntry(
        en="street", en_indef="a street", en_def="the street", en_pl="streets", countable=True, key_word="street",
        tr_nom="cadde", tr_indef="bir cadde", tr_acc="caddeyi", tr_dat_indef="bir caddeye", tr_bare_dat="caddeye",
        tr_my="caddem", tr_my_acc="caddemi", tr_your="cadden", tr_your_acc="caddeni", tr_num_stem="cadde",
        tags=frozenset({"LENGTHABLE", "CLEANABLE", "PUBLIC_OBJ"}),
    ),
    NounEntry(
        en="dog", en_indef="a dog", en_def="the dog", en_pl="dogs", countable=True, key_word="dog",
        tr_nom="köpek", tr_indef="bir köpek", tr_acc="köpeği", tr_dat_indef="bir köpeğe", tr_bare_dat="köpeğe",
        tr_my="köpeğim", tr_my_acc="köpeğimi", tr_your="köpeğin", tr_your_acc="köpeğini", tr_num_stem="köpek",
        tags=frozenset({"ANIMAL", "SIZEABLE"}),
    ),
    NounEntry(
        en="cat", en_indef="a cat", en_def="the cat", en_pl="cats", countable=True, key_word="cat",
        tr_nom="kedi", tr_indef="bir kedi", tr_acc="kediyi", tr_dat_indef="bir kediye", tr_bare_dat="kediye",
        tr_my="kedim", tr_my_acc="kedimi", tr_your="kedin", tr_your_acc="kedini", tr_num_stem="kedi",
        tags=frozenset({"ANIMAL", "SIZEABLE"}),
    ),
    NounEntry(
        en="bird", en_indef="a bird", en_def="the bird", en_pl="birds", countable=True, key_word="bird",
        tr_nom="kuş", tr_indef="bir kuş", tr_acc="kuşu", tr_dat_indef="bir kuşa", tr_bare_dat="kuşa",
        tr_my="kuşum", tr_my_acc="kuşumu", tr_your="kuşun", tr_your_acc="kuşunu", tr_num_stem="kuş",
        tags=frozenset({"ANIMAL", "SIZEABLE"}),
    ),
    NounEntry(
        en="picture", en_indef="a picture", en_def="the picture", en_pl="pictures", countable=True, key_word="picture",
        tr_nom="resim", tr_indef="bir resim", tr_acc="resmi", tr_dat_indef="bir resme", tr_bare_dat="resme",
        tr_my="resmim", tr_my_acc="resmimi", tr_your="resmin", tr_your_acc="resmini", tr_num_stem="resim",
        tags=frozenset({"SIZEABLE", "PUT_TABLE", "PUT_DESK"}),
    ),
    NounEntry(
        en="medicine", en_indef="medicine", en_def="the medicine", en_pl=None, countable=False, key_word="medicine",
        tr_nom="ilaç", tr_indef="ilaç", tr_acc="ilacı", tr_dat_indef="ilaca", tr_bare_dat="ilaca",
        tr_my="ilacım", tr_my_acc="ilacımı", tr_your="ilacın", tr_your_acc="ilacını", tr_num_stem=None,
        tags=frozenset({"BUYABLE", "PUT_TABLE", "PUT_BAG"}),
    ),
)

HUMAN_ADJS: tuple[HumanAdjEntry, ...] = (
    HumanAdjEntry("good", "good", "iyiyim", "iyisin", "iyi", "iyiyiz", "iyiler", "iyi", "iyi misin", "iyiler mi"),
    HumanAdjEntry("tired", "tired", "yorgunum", "yorgunsun", "yorgun", "yorgunuz", "yorgunlar", "yorgun", "yorgun musun", "yorgunlar mı"),
    HumanAdjEntry("hungry", "hungry", "açım", "açsın", "aç", "açız", "açlar", "aç", "aç mısın", "açlar mı"),
    HumanAdjEntry("thirsty", "thirsty", "susamışım", "susamışsın", "susamış", "susamışız", "susamışlar", "susamış", "susamış mısın", "susamışlar mı"),
    HumanAdjEntry("happy", "happy", "mutluyum", "mutlusun", "mutlu", "mutluyuz", "mutlular", "mutlu", "mutlu musun", "mutlular mı"),
    HumanAdjEntry("sad", "sad", "üzgünüm", "üzgünsün", "üzgün", "üzgünüz", "üzgünler", "üzgün", "üzgün müsün", "üzgünler mi"),
    HumanAdjEntry("busy", "busy", "meşgulüm", "meşgulsün", "meşgul", "meşgulüz", "meşguller", "meşgul", "meşgul müsün", "meşguller mi"),
    HumanAdjEntry("sick", "sick", "hastayım", "hastasın", "hasta", "hastayız", "hastalar", "hasta", "hasta mısın", "hastalar mı"),
    HumanAdjEntry("ready", "ready", "hazırım", "hazırsın", "hazır", "hazırız", "hazırlar", "hazır", "hazır mısın", "hazırlar mı"),
)

OBJ_ADJS: tuple[ObjAdjEntry, ...] = (
    ObjAdjEntry("red", "a", "red", "kırmızı", frozenset({"COLORABLE"}), gradable=False),
    ObjAdjEntry("blue", "a", "blue", "mavi", frozenset({"COLORABLE"}), gradable=False),
    ObjAdjEntry("green", "a", "green", "yeşil", frozenset({"COLORABLE"}), gradable=False),
    ObjAdjEntry("yellow", "a", "yellow", "sarı", frozenset({"COLORABLE"}), gradable=False),
    ObjAdjEntry("white", "a", "white", "beyaz", frozenset({"COLORABLE"}), gradable=False),
    ObjAdjEntry("black", "a", "black", "siyah", frozenset({"COLORABLE"}), gradable=False),
    ObjAdjEntry("big", "a", "big", "büyük", frozenset({"SIZEABLE"})),
    ObjAdjEntry("small", "a", "small", "küçük", frozenset({"SIZEABLE"})),
    ObjAdjEntry("hot", "a", "hot", "sıcak", frozenset({"DRINK_HOT", "TEMP_HOT"})),
    ObjAdjEntry("cold", "a", "cold", "soğuk", frozenset({"DRINK_COLD", "TEMP_COLD"})),
    ObjAdjEntry("fast", "a", "fast", "hızlı", frozenset({"VEHICLE", "ANIMAL"})),
    ObjAdjEntry("slow", "a", "slow", "yavaş", frozenset({"VEHICLE", "ANIMAL"})),
    ObjAdjEntry("clean", "a", "clean", "temiz", frozenset({"CLEANABLE"})),
    ObjAdjEntry("dirty", "a", "dirty", "kirli", frozenset({"CLEANABLE"})),
    ObjAdjEntry("new", "a", "new", "yeni", frozenset({"AGEABLE"})),
    ObjAdjEntry("old", "an", "old", "eski", frozenset({"AGEABLE"})),
    ObjAdjEntry("long", "a", "long", "uzun", frozenset({"LENGTHABLE"})),
    ObjAdjEntry("short", "a", "short", "kısa", frozenset({"LENGTHABLE"})),
)

PERSONS: tuple[PersonEntry, ...] = (
    PersonEntry("my mother", "mother", "annem", "annemi", "anneme", "annemle"),
    PersonEntry("my father", "father", "babam", "babamı", "babama", "babamla", can_work=True),
    PersonEntry("my sister", "sister", "kız kardeşim", "kız kardeşimi", "kız kardeşime", "kız kardeşimle", can_study=True),
    PersonEntry("my brother", "brother", "erkek kardeşim", "erkek kardeşimi", "erkek kardeşime", "erkek kardeşimle", can_study=True),
    PersonEntry("my son", "son", "oğlum", "oğlumu", "oğluma", "oğlumla", can_study=True),
    PersonEntry("my daughter", "daughter", "kızım", "kızımı", "kızıma", "kızımla", can_study=True),
    PersonEntry("my friend", "friend", "arkadaşım", "arkadaşımı", "arkadaşıma", "arkadaşımla", can_work=True, can_study=True),
    PersonEntry("the teacher", "teacher", "öğretmen", "öğretmeni", "öğretmene", "öğretmenle", can_work=True),
    PersonEntry("the student", "student", "öğrenci", "öğrenciyi", "öğrenciye", "öğrenciyle", can_study=True),
    PersonEntry("the doctor", "doctor", "doktor", "doktoru", "doktora", "doktorla", can_work=True),
    PersonEntry("the cook", "cook", "aşçı", "aşçıyı", "aşçıya", "aşçıyla", can_work=True),
    PersonEntry("the boy", "boy", "erkek çocuk", "erkek çocuğu", "erkek çocuğa", "erkek çocukla", can_study=True),
    PersonEntry("the girl", "girl", "kız çocuk", "kız çocuğu", "kız çocuğa", "kız çocukla", can_study=True),
)

PLACES: tuple[PlaceEntry, ...] = (
    PlaceEntry("home", "home", "at home", "from home", "home", "ev", "eve", "evde", "evden", can_live=False),
    PlaceEntry("school", "to school", "at school", "from school", "school", "okul", "okula", "okulda", "okuldan"),
    PlaceEntry("work", "to work", "at work", "from work", "work", "iş", "işe", "işte", "işten", can_walk=True, can_stay=False, can_near=False),
    PlaceEntry("the kitchen", "to the kitchen", "in the kitchen", "from the kitchen", "kitchen", "mutfak", "mutfağa", "mutfakta", "mutfaktan", can_walk=False, can_near=False),
    PlaceEntry("my room", "to my room", "in my room", "from my room", "room", "odam", "odama", "odamda", "odamdan", can_walk=False, can_near=False),
    PlaceEntry("the market", "to the market", "at the market", "from the market", "market", "market", "markete", "markette", "marketten", can_stay=False),
    PlaceEntry("the shop", "to the shop", "at the shop", "from the shop", "shop", "dükkan", "dükkana", "dükkanda", "dükkandan", can_stay=False),
    PlaceEntry("the hospital", "to the hospital", "at the hospital", "from the hospital", "hospital", "hastane", "hastaneye", "hastanede", "hastaneden"),
    PlaceEntry("the park", "to the park", "in the park", "from the park", "park", "park", "parka", "parkta", "parktan"),
    PlaceEntry("the city", "to the city", "in the city", "from the city", "city", "şehir", "şehre", "şehirde", "şehirden", can_live=True, can_walk=False, can_near=False),
    PlaceEntry("the bathroom", "to the bathroom", "in the bathroom", "from the bathroom", "bathroom", "banyo", "banyoya", "banyoda", "banyodan", can_walk=False, can_stay=False, can_near=False),
)

NUMBERS: tuple[tuple[str, str, str], ...] = (
    ("two", "iki", "two"),
    ("three", "üç", "three"),
    ("four", "dört", "four"),
    ("five", "beş", "five"),
    ("six", "altı", "six"),
    ("seven", "yedi", "seven"),
    ("eight", "sekiz", "eight"),
    ("nine", "dokuz", "nine"),
    ("ten", "on", "ten"),
)

TIME_ROUTINES: tuple[tuple[str, str, str], ...] = (
    ("now", "şimdi", "now"),
    ("today", "bugün", "today"),
    ("tomorrow", "yarın", "tomorrow"),
    ("in the morning", "sabah", "morning"),
    ("in the afternoon", "öğleden sonra", "afternoon"),
    ("in the evening", "akşam", "evening"),
    ("at night", "gece", "night"),
)


def _cap(s: str) -> str:
    """Turkce bas harf buyutme (i->İ, ı->I) kurallarina tam uyumlu."""
    if not s:
        return s
    first = "İ" if s[0] == "i" else ("I" if s[0] == "ı" else s[0].upper())
    return first + s[1:]


_PALATAL_FRONT_EXCEPTIONS = {
    "meşgul",
    "saat",
    "kalp",
    "hayal",
    "alkol",
    "rol",
    "gol",
}


def _tr_mi(phrase: str) -> str:
    """Turkce soru eki (mı/mi/mu/mü) buyuk unlu uyumuna gore belirlenir."""
    words = phrase.strip().split()
    if not words:
        return "mi"
    last_word = (
        words[-1]
        .strip(".,?!;:\"'()")
        .replace("İ", "i")
        .replace("I", "ı")
        .lower()
    )
    if last_word in _PALATAL_FRONT_EXCEPTIONS:
        vowels = [c for c in last_word if c in "aeıioöuü"]
        if vowels and vowels[-1] in ("o", "u", "ö", "ü"):
            return "mü"
        return "mi"
    vowels = [c for c in last_word if c in "aeıioöuü"]
    if not vowels:
        return "mi"
    last_v = vowels[-1]
    if last_v in ("a", "ı"):
        return "mı"
    if last_v in ("e", "i"):
        return "mi"
    if last_v in ("o", "u"):
        return "mu"
    return "mü"


def _add(out: list[tuple[str, str, str]], seen: set[str], en: str, tr: str, kw: str) -> None:
    en_c = en.strip()
    tr_c = tr.strip()
    key = en_c.lower()
    if key not in seen:
        seen.add(key)
        out.append((en_c, tr_c, kw))


def build_deps_pre_a1_hybrid_sentences() -> list[tuple[str, str, str]]:
    """
    Katman 1 (350 el yapimi cekirdek) + Katman 2 (dogrulanmis morfolojik/anlamsal uretim)
    birlestirerek DEPS Pre-A1 icin sifir hatali genis cumle havuzu dondurur.
    """
    out: list[tuple[str, str, str]] = []
    seen: set[str] = set()

    # Katman 1: Altin cekirdek once eklenir (tekillesmede oncelikli)
    for en, tr, kw in DEPS_PRE_A1_SENTENCES_POOL:
        _add(out, seen, en, tr, kw)

    # 1. Temel istek / ihtiyac / sahiplik / sevme (NOUNS)
    for n in NOUNS:
        if "DRINK" in n.tags or "FOOD_EAT" in n.tags or "BUYABLE" in n.tags or "SCHOOL_ITEM" in n.tags or "CARRYABLE" in n.tags:
            _add(out, seen, f"I want {n.en_indef}.", f"{_cap(n.tr_indef)} istiyorum.", n.key_word)
            _add(out, seen, f"I do not want {n.en_indef}.", f"{_cap(n.tr_indef)} istemiyorum.", n.key_word)
            _add(out, seen, f"Do you want {n.en_indef}?", f"{_cap(n.tr_indef)} istiyor musun?", n.key_word)
            if "PUBLIC_OBJ" not in n.tags:
                _add(out, seen, f"I have {n.en_indef}.", f"{_cap(n.tr_my)} var.", n.key_word)
                _add(out, seen, f"I do not have {n.en_indef}.", f"{_cap(n.tr_my)} yok.", n.key_word)
                _add(out, seen, f"Do you have {n.en_indef}?", f"{_cap(n.tr_your)} var mı?", n.key_word)
            _add(out, seen, f"I need {n.en_indef}.", f"{_cap(n.tr_dat_indef)} ihtiyacım var.", n.key_word)
            _add(out, seen, f"Do you need {n.en_indef}?", f"{_cap(n.tr_dat_indef)} ihtiyacın var mı?", n.key_word)
            if n.en != "medicine":
                if n.countable and n.en_pl and n.tr_num_stem:
                    _add(out, seen, f"I like {n.en_pl}.", f"{_cap(n.tr_num_stem)} severim.", n.key_word)
                else:
                    _add(out, seen, f"I like {n.en}.", f"{_cap(n.tr_acc)} severim.", n.key_word)
            _add(out, seen, f"Give me {n.en_indef}, please.", f"Lütfen bana {n.tr_indef} ver.", n.key_word)
            if n.en not in ("car", "computer", "house"):
                _add(out, seen, f"Bring me {n.en_indef}, please.", f"Lütfen bana {n.tr_indef} getir.", n.key_word)
            if n.en not in ("car", "computer"):
                _add(out, seen, f"Can I have {n.en_indef}?", f"{_cap(n.tr_indef)} alabilir miyim?", n.key_word)

    # 2. Yeme ve icme + ogun / sicaklik uyumu
    for n in NOUNS:
        if "FOOD_EAT" in n.tags:
            _add(out, seen, f"I eat {n.en_indef}.", f"{_cap(n.tr_indef)} yiyorum.", n.key_word)
            _add(out, seen, f"We eat {n.en_indef}.", f"{_cap(n.tr_indef)} yiyoruz.", n.key_word)
            _add(out, seen, f"Do you eat {n.en_indef}?", f"{_cap(n.tr_indef)} yer misin?", n.key_word)
            _add(out, seen, f"He eats {n.en_indef}.", f"O {n.tr_indef} yiyor.", n.key_word)
            _add(out, seen, f"She eats {n.en_indef}.", f"O {n.tr_indef} yiyor.", n.key_word)
            _add(out, seen, f"I eat {n.en_indef} for breakfast.", f"Kahvaltıda {n.tr_indef} yerim.", "breakfast")
            _add(out, seen, f"We eat {n.en_indef} for dinner.", f"Akşam yemeğinde {n.tr_indef} yeriz.", "dinner")
        if "DRINK" in n.tags:
            _add(out, seen, f"I drink {n.en}.", f"{_cap(n.tr_nom)} içiyorum.", n.key_word)
            _add(out, seen, f"We drink {n.en}.", f"{_cap(n.tr_nom)} içiyoruz.", n.key_word)
            _add(out, seen, f"Do you drink {n.en}?", f"{_cap(n.tr_nom)} içer misin?", n.key_word)
            _add(out, seen, f"He drinks {n.en}.", f"O {n.tr_nom} içiyor.", n.key_word)
            _add(out, seen, f"She drinks {n.en}.", f"O {n.tr_nom} içiyor.", n.key_word)
            _add(out, seen, f"I drink {n.en} in the morning.", f"Sabah {n.tr_nom} içerim.", "morning")
        if "DRINK_HOT" in n.tags:
            _add(out, seen, f"I want hot {n.en}.", f"Sıcak {n.tr_nom} istiyorum.", n.key_word)
            _add(out, seen, f"I drink hot {n.en}.", f"Sıcak {n.tr_nom} içiyorum.", n.key_word)
        if "DRINK_COLD" in n.tags:
            _add(out, seen, f"I want cold {n.en}.", f"Soğuk {n.tr_nom} istiyorum.", n.key_word)
            _add(out, seen, f"I drink cold {n.en}.", f"Soğuk {n.tr_nom} içiyorum.", n.key_word)

    # 3. 3. tekil sahis fiilleri (He / She + aile / kisiler) - ASLA does/has yok
    subj_3sg = [
        ("He", "O", "he"),
        ("She", "O", "she"),
        ("My mother", "Annem", "mother"),
        ("My father", "Babam", "father"),
        ("My sister", "Kız kardeşim", "sister"),
        ("My brother", "Erkek kardeşim", "brother"),
        ("My friend", "Arkadaşım", "friend"),
    ]
    sample_obj_3sg = [n for n in NOUNS if n.en in ("water", "tea", "coffee", "milk", "bread", "cheese", "apple", "banana", "book", "pen", "bag", "phone", "car", "watch")]
    for s_en, s_tr, s_kw in subj_3sg:
        for n in sample_obj_3sg:
            _add(out, seen, f"{s_en} wants {n.en_indef}.", f"{s_tr} {n.tr_indef} istiyor.", n.key_word)
            if n.countable and n.en_pl:
                _add(out, seen, f"{s_en} likes {n.en_pl}.", f"{s_tr} {n.tr_acc} seviyor.", n.key_word)
            else:
                _add(out, seen, f"{s_en} likes {n.en}.", f"{s_tr} {n.tr_acc} seviyor.", n.key_word)
            if "BUYABLE" in n.tags and n.en != "car":
                _add(out, seen, f"{s_en} buys {n.en_indef}.", f"{s_tr} {n.tr_indef} alıyor.", "buy")
        _add(out, seen, f"{s_en} reads a book.", f"{s_tr} bir kitap okuyor.", s_kw)

    # 4. Insan sifatlari ve durumlari
    for hadj in HUMAN_ADJS:
        _add(out, seen, f"I am {hadj.en}.", f"{_cap(hadj.tr_1sg)}.", hadj.key_word)
        _add(out, seen, f"I am not {hadj.en}.", f"{_cap(hadj.tr_neg_stem)} değilim.", hadj.key_word)
        _add(out, seen, f"You are {hadj.en}.", f"{_cap(hadj.tr_2sg)}.", hadj.key_word)
        _add(out, seen, f"You are not {hadj.en}.", f"{_cap(hadj.tr_neg_stem)} değilsin.", hadj.key_word)
        _add(out, seen, f"Are you {hadj.en}?", f"{_cap(hadj.tr_q_2sg)}?", hadj.key_word)
        _add(out, seen, f"He is {hadj.en}.", f"O {hadj.tr_3sg}.", hadj.key_word)
        _add(out, seen, f"He is not {hadj.en}.", f"O {hadj.tr_neg_stem} değil.", hadj.key_word)
        _add(out, seen, f"She is {hadj.en}.", f"O {hadj.tr_3sg}.", hadj.key_word)
        _add(out, seen, f"She is not {hadj.en}.", f"O {hadj.tr_neg_stem} değil.", hadj.key_word)
        _add(out, seen, f"We are {hadj.en}.", f"{_cap(hadj.tr_1pl)}.", hadj.key_word)
        _add(out, seen, f"We are not {hadj.en}.", f"{_cap(hadj.tr_neg_stem)} değiliz.", hadj.key_word)
        _add(out, seen, f"They are {hadj.en}.", f"Onlar {hadj.tr_3pl}.", hadj.key_word)
        _add(out, seen, f"They are not {hadj.en}.", f"Onlar {hadj.tr_neg_stem} değil.", hadj.key_word)
        _add(out, seen, f"Are they {hadj.en}?", f"Onlar {hadj.tr_q_3pl}?", hadj.key_word)
        for p in PERSONS[:8]:
            _add(out, seen, f"{_cap(p.en)} is {hadj.en}.", f"{_cap(p.tr_nom)} {hadj.tr_3sg}.", hadj.key_word)
            _add(out, seen, f"{_cap(p.en)} is not {hadj.en}.", f"{_cap(p.tr_nom)} {hadj.tr_neg_stem} değil.", hadj.key_word)

    # 5. Nesne / Arac / Hayvan sifat tamlamalari ve yuklemleri (sadece allowed_tags!)
    for n in NOUNS:
        for oadj in OBJ_ADJS:
            if not (n.tags & oadj.allowed_tags):
                continue
            _add(out, seen, f"This {n.en} is {oadj.en}.", f"Bu {n.tr_nom} {oadj.tr}.", n.key_word)
            _add(out, seen, f"That {n.en} is {oadj.en}.", f"Şu {n.tr_nom} {oadj.tr}.", n.key_word)
            _add(out, seen, f"The {n.en} is not {oadj.en}.", f"{_cap(n.tr_nom)} {oadj.tr} değil.", n.key_word)
            if "PUBLIC_OBJ" not in n.tags:
                _add(out, seen, f"My {n.en} is {oadj.en}.", f"{_cap(n.tr_my)} {oadj.tr}.", n.key_word)
            if oadj.gradable:
                _add(out, seen, f"The {n.en} is very {oadj.en}.", f"{_cap(n.tr_nom)} çok {oadj.tr}.", oadj.key_word)
            if n.countable:
                if oadj.en not in ("clean", "dirty", "long", "short") and "PUBLIC_OBJ" not in n.tags:
                    _add(out, seen, f"I have {oadj.en_art} {oadj.en} {n.en}.", f"{_cap(oadj.tr)} bir {n.tr_my} var.", n.key_word)
                if oadj.en not in ("clean", "dirty"):
                    _add(out, seen, f"I see {oadj.en_art} {oadj.en} {n.en}.", f"{_cap(oadj.tr)} bir {n.tr_nom} görüyorum.", n.key_word)
            else:
                _add(out, seen, f"I like {oadj.en} {n.en}.", f"{_cap(oadj.tr)} {n.tr_acc} severim.", n.key_word)

    # 6. Konum, hareket ve mekanlar
    for pl in PLACES:
        if pl.can_go:
            _add(out, seen, f"I go {pl.to_en}.", f"{_cap(pl.tr_to)} gidiyorum.", pl.key_word)
            _add(out, seen, f"I want to go {pl.to_en}.", f"{_cap(pl.tr_to)} gitmek istiyorum.", pl.key_word)
            _add(out, seen, f"Do not go {pl.to_en}.", f"{_cap(pl.tr_to)} gitme.", pl.key_word)
            _add(out, seen, f"We go {pl.to_en}.", f"{_cap(pl.tr_to)} gidiyoruz.", pl.key_word)
            _add(out, seen, f"They go {pl.to_en}.", f"Onlar {pl.tr_to} gidiyor.", pl.key_word)
        if pl.can_walk:
            _add(out, seen, f"I walk {pl.to_en}.", f"{_cap(pl.tr_to)} yürüyerek gidiyorum.", "walk")
            _add(out, seen, f"We walk {pl.to_en}.", f"{_cap(pl.tr_to)} yürüyoruz.", "walk")
        if pl.can_stay:
            _add(out, seen, f"I stay {pl.at_en}.", f"{_cap(pl.tr_at)} kalıyorum.", "stay")
            _add(out, seen, f"Stay {pl.at_en}, please.", f"Lütfen {pl.tr_at} kal.", "stay")
        if pl.can_live:
            _add(out, seen, f"I live {pl.at_en}.", f"{_cap(pl.tr_at)} yaşıyorum.", "live")
            _add(out, seen, f"We live {pl.at_en}.", f"{_cap(pl.tr_at)} yaşıyoruz.", "live")
        if pl.can_near and pl.en_nom != "home":
            _add(out, seen, f"{_cap(pl.en_nom)} is near my house.", f"{_cap(pl.tr_nom)} evimin yakınında.", pl.key_word)
            _add(out, seen, f"{_cap(pl.en_nom)} is not far.", f"{_cap(pl.tr_nom)} uzak değil.", "far")
            _add(out, seen, f"Where is {pl.en_nom}?", f"{_cap(pl.tr_nom)} nerede?", pl.key_word)
        for p in PERSONS[:9]:
            _add(out, seen, f"{_cap(p.en)} is {pl.at_en}.", f"{_cap(p.tr_nom)} {pl.tr_at}.", p.key_word)
            _add(out, seen, f"{_cap(p.en)} is not {pl.at_en}.", f"{_cap(p.tr_nom)} {pl.tr_at} değil.", p.key_word)

    # 7. Yerlestirme (put ... on/in ...) ve Nerede?
    for n in NOUNS:
        if "PUT_TABLE" in n.tags:
            _add(out, seen, f"Put {n.en_def} on the table.", f"{_cap(n.tr_acc)} masanın üstüne koy.", n.key_word)
            _add(out, seen, f"{_cap(n.en_def)} is on the table.", f"{_cap(n.tr_nom)} masanın üstünde.", n.key_word)
        if "PUT_DESK" in n.tags:
            _add(out, seen, f"Put {n.en_def} on the desk.", f"{_cap(n.tr_acc)} sıranın üstüne koy.", n.key_word)
            _add(out, seen, f"{_cap(n.en_def)} is on the desk.", f"{_cap(n.tr_nom)} sıranın üstünde.", n.key_word)
        if "PUT_BAG" in n.tags:
            _add(out, seen, f"Put {n.en_def} in the bag.", f"{_cap(n.tr_acc)} çantanın içine koy.", n.key_word)
            _add(out, seen, f"{_cap(n.en_def)} is in my bag.", f"{_cap(n.tr_nom)} çantamın içinde.", n.key_word)
        if "PUT_CHAIR" in n.tags:
            _add(out, seen, f"Put {n.en_def} on the chair.", f"{_cap(n.tr_acc)} sandalyenin üstüne koy.", n.key_word)
        if n.countable and "PUBLIC_OBJ" not in n.tags:
            _add(out, seen, f"Where is my {n.en}?", f"{_cap(n.tr_my)} nerede?", n.key_word)

    # 8. Ac/Kapat, Elektronik, Yikama
    for n in NOUNS:
        if "OPENABLE" in n.tags:
            _add(out, seen, f"Open {n.en_def}, please.", f"Lütfen {n.tr_acc} aç.", n.key_word)
            _add(out, seen, f"Close {n.en_def}, please.", f"Lütfen {n.tr_acc} kapat.", n.key_word)
            _add(out, seen, f"Do not open {n.en_def}.", f"{_cap(n.tr_acc)} açma.", n.key_word)
            _add(out, seen, f"Do not close {n.en_def}.", f"{_cap(n.tr_acc)} kapatma.", n.key_word)
        if "ELECTRONIC" in n.tags:
            _add(out, seen, f"Turn on {n.en_def}, please.", f"Lütfen {n.tr_acc} aç.", n.key_word)
            _add(out, seen, f"Turn off {n.en_def}, please.", f"Lütfen {n.tr_acc} kapat.", n.key_word)
            _add(out, seen, f"Do not turn off {n.en_def}.", f"{_cap(n.tr_acc)} kapatma.", "turn off")
        if "WASHABLE" in n.tags:
            _add(out, seen, f"Wash {n.en_def}, please.", f"Lütfen {n.tr_acc} yıka.", n.key_word)

    # 9. Alisveris, Fiyat ve Sayilar
    for n in NOUNS:
        if "BUYABLE" in n.tags and n.en not in ("car", "computer", "medicine"):
            _add(out, seen, f"I buy {n.en_indef} at the market.", f"Marketten {n.tr_indef} alıyorum.", n.key_word)
            _add(out, seen, f"We buy {n.en_indef} at the shop.", f"Dükkandan {n.tr_indef} alıyoruz.", "shop")
        if "BUYABLE" in n.tags:
            _add(out, seen, f"How much is {n.en_def}?", f"{_cap(n.tr_nom)} ne kadar?", n.key_word)
            if n.countable:
                _add(out, seen, f"How much is this {n.en}?", f"Bu {n.tr_nom} ne kadar?", "much")

    countable_for_nums = [n for n in NOUNS if n.countable and n.en_pl and n.tr_num_stem and n.en in (
        "apple", "banana", "orange", "egg", "book", "notebook", "pen", "pencil", "eraser", "bag", "plate", "cup", "glass", "chair"
    )]
    animals_for_nums = [n for n in NOUNS if "ANIMAL" in n.tags and n.en_pl and n.tr_num_stem]
    for num_en, num_tr, num_kw in NUMBERS:
        for n in countable_for_nums:
            _add(out, seen, f"I have {num_en} {n.en_pl}.", f"{_cap(num_tr)} {n.tr_my} var.", num_kw)
            _add(out, seen, f"Give me {num_en} {n.en_pl}, please.", f"Lütfen bana {num_tr} {n.tr_num_stem} ver.", n.key_word)
            _add(out, seen, f"Take {num_en} {n.en_pl}.", f"{_cap(num_tr)} {n.tr_num_stem} al.", num_kw)
            _add(out, seen, f"We need {num_en} {n.en_pl}.", f"{_cap(num_tr)} {n.tr_bare_dat} ihtiyacımız var.", n.key_word)
            _add(out, seen, f"I see {num_en} {n.en_pl}.", f"{_cap(num_tr)} {n.tr_num_stem} görüyorum.", n.key_word)
        for a in animals_for_nums:
            _add(out, seen, f"I see {num_en} {a.en_pl}.", f"{_cap(num_tr)} {a.tr_num_stem} görüyorum.", a.key_word)

    # 10. Bulma / Kaybetme / Tutma / Kullanma
    for n in NOUNS:
        if "CARRYABLE" in n.tags:
            _add(out, seen, f"I cannot find my {n.en}.", f"{_cap(n.tr_my_acc)} bulamıyorum.", n.key_word)
            _add(out, seen, f"Do not lose your {n.en}.", f"{_cap(n.tr_your_acc)} kaybetme.", n.key_word)
            _add(out, seen, f"Hold my {n.en}, please.", f"Lütfen {n.tr_my_acc} tut.", "hold")
            _add(out, seen, f"Take your {n.en}.", f"{_cap(n.tr_your_acc)} al.", n.key_word)
        if "USABLE" in n.tags:
            _add(out, seen, f"I use {n.en_indef}.", f"{_cap(n.tr_indef)} kullanıyorum.", "use")
            _add(out, seen, f"Can I use your {n.en}?", f"{_cap(n.tr_your_acc)} kullanabilir miyim?", n.key_word)

    # 11. Iletisim, Yetenek, Is ve Okul
    for p in PERSONS:
        _add(out, seen, f"Help {p.en}, please.", f"Lütfen {p.tr_dat} yardım et.", p.key_word)
        _add(out, seen, f"Can you help {p.en}?", f"{_cap(p.tr_dat)} yardım edebilir misin?", p.key_word)
        _add(out, seen, f"Call {p.en}, please.", f"Lütfen {p.tr_acc} ara.", p.key_word)
        _add(out, seen, f"Wait for {p.en}, please.", f"Lütfen {p.tr_acc} bekle.", p.key_word)
        _add(out, seen, f"Listen to {p.en}, please.", f"Lütfen {p.tr_acc} dinle.", "listen")
        _add(out, seen, f"Speak to {p.en}, please.", f"Lütfen {p.tr_with} konuş.", "speak")
        _add(out, seen, f"Ask {p.en}, please.", f"Lütfen {p.tr_dat} sor.", "ask")
        _add(out, seen, f"I love {p.en}.", f"{_cap(p.tr_acc)} seviyorum.", p.key_word)
        _add(out, seen, f"I understand {p.en}.", f"{_cap(p.tr_acc)} anlıyorum.", "understand")
        _add(out, seen, f"I go with {p.en}.", f"{_cap(p.tr_with)} gidiyorum.", "with")
        _add(out, seen, f"Who is {p.en}?", f"{_cap(p.tr_nom)} kim?", p.key_word)
        if p.can_work:
            _add(out, seen, f"{_cap(p.en)} works at the hospital.", f"{_cap(p.tr_nom)} hastanede çalışıyor.", p.key_word)
            _add(out, seen, f"{_cap(p.en)} works in the city.", f"{_cap(p.tr_nom)} şehirde çalışıyor.", p.key_word)
        if p.can_study:
            _add(out, seen, f"{_cap(p.en)} studies at school.", f"{_cap(p.tr_nom)} okulda ders çalışıyor.", p.key_word)
            _add(out, seen, f"{_cap(p.en)} learns fast.", f"{_cap(p.tr_nom)} hızlı öğreniyor.", "learn")

    # 12. Iyelik & Isaret cumleleri
    poss_items = [n for n in NOUNS if n.countable and n.en in (
        "bag", "book", "notebook", "pen", "pencil", "eraser", "ruler", "phone", "computer", "watch", "cup", "plate", "car", "house", "room", "dog", "cat", "towel"
    )]
    for n in poss_items:
        _add(out, seen, f"This is my {n.en}.", f"Bu benim {n.tr_my}.", n.key_word)
        _add(out, seen, f"This is your {n.en}.", f"Bu senin {n.tr_your}.", n.key_word)
        _add(out, seen, f"Is this your {n.en}?", f"Bu senin {n.tr_your} {_tr_mi(n.tr_your)}?", n.key_word)
        _add(out, seen, f"That {n.en} is mine.", f"Şu {n.tr_nom} benimki.", "mine")
        _add(out, seen, f"This {n.en} is yours.", f"Bu {n.tr_nom} seninki.", "yours")
        _add(out, seen, f"That {n.en} is hers.", f"Şu {n.tr_nom} onunki.", "hers")

    # Yukaridaki 'his' icin dogal olan 'This is his book' vs yerine sadece Turkcede iyelik eki net olanlar:
    _add(out, seen, "This is his phone.", "Bu onun telefonu.", "his")
    _add(out, seen, "This is his watch.", "Bu onun kol saati.", "his")
    _add(out, seen, "This is his car.", "Bu onun arabası.", "his")
    _add(out, seen, "This is his bag.", "Bu onun çantası.", "his")
    _add(out, seen, "This is his book.", "Bu onun kitabı.", "his")
    _add(out, seen, "This is her phone.", "Bu onun telefonu.", "her")
    _add(out, seen, "This is her watch.", "Bu onun kol saati.", "her")
    _add(out, seen, "This is her car.", "Bu onun arabası.", "her")
    _add(out, seen, "This is her room.", "Bu onun odası.", "her")
    _add(out, seen, "This is our house.", "Bu bizim evimiz.", "our")
    _add(out, seen, "This is our car.", "Bu bizim arabamız.", "our")
    _add(out, seen, "This is our class.", "Bu bizim sınıfımız.", "class")
    _add(out, seen, "This is their house.", "Bu onların evi.", "their")
    _add(out, seen, "This is their car.", "Bu onların arabası.", "their")

    # 13. Zaman zarfli dogal rutinler
    routines = [
        ("I study", "Ders çalışıyorum", "study"),
        ("I work", "Çalışıyorum", "work"),
        ("We eat dinner", "Akşam yemeği yiyoruz", "dinner"),
        ("We eat breakfast", "Kahvaltı yapıyoruz", "breakfast"),
        ("I read a book", "Kitap okuyorum", "read"),
        ("We walk in the park", "Parkta yürüyoruz", "park"),
        ("I come home", "Eve geliyorum", "home"),
        ("I go to school", "Okula gidiyorum", "school"),
        ("We play", "Oynuyoruz", "play"),
        ("I stay home", "Evde kalıyorum", "stay"),
    ]
    for t_en, t_tr, t_kw in TIME_ROUTINES:
        for r_en, r_tr, r_kw in routines:
            # Gece kahvalti gibi anlamsiz rutinleri ele
            if t_kw == "night" and r_kw in ("breakfast", "school", "park"):
                continue
            if t_kw == "morning" and r_kw == "dinner":
                continue
            if t_kw == "evening" and r_kw == "breakfast":
                continue
            if t_kw == "afternoon" and r_kw == "breakfast":
                continue
            _add(out, seen, f"{r_en} {t_en}.", f"{_cap(t_tr)} {r_tr.lower()}.", t_kw)

    # 14. Secenek, miktar, baglac ve gunluk ifadeler
    pairs_or = [
        ("tea", "coffee", "çay", "kahve", "or"),
        ("water", "milk", "su", "süt", "milk"),
        ("water", "juice", "su", "meyve suyu", "juice"),
        ("an apple", "a banana", "elma", "muz", "banana"),
        ("bread", "rice", "ekmek", "pilav", "rice"),
        ("meat", "chicken", "et", "tavuk", "chicken"),
        ("chicken", "fish", "tavuk", "balık", "fish"),
        ("a pen", "a pencil", "tükenmez kalem", "kurşun kalem", "pencil"),
    ]
    for a_en, b_en, a_tr, b_tr, kw in pairs_or:
        _add(out, seen, f"Do you want {a_en} or {b_en}?", f"{_cap(a_tr)} {_tr_mi(a_tr)} {b_tr} {_tr_mi(b_tr)} istiyorsun?", kw)
        _add(out, seen, f"We have {a_en} and {b_en}.", f"{_cap(a_tr)} ve {b_tr} var.", kw)

    for n in NOUNS:
        if n.countable is False and n.en in ("water", "tea", "coffee", "milk", "juice", "bread", "cheese", "meat", "rice", "soup", "fruit", "sugar", "salt", "paper"):
            _add(out, seen, f"I want some {n.en}.", f"Biraz {n.tr_nom} istiyorum.", "some")
            _add(out, seen, f"Give me more {n.en}, please.", f"Lütfen bana daha fazla {n.tr_nom} ver.", "more")
            _add(out, seen, f"We have enough {n.en}.", f"Yeterli {n.tr_nom} var.", "enough")

    # 15. Ek saglik, sinif ve gunluk kalip cesitlemeleri
    extra_natural = [
        ("I have money.", "Param var.", "money"),
        ("I do not have money.", "Param yok.", "money"),
        ("I drink coffee without sugar.", "Kahveyi şekersiz içerim.", "without"),
        ("I eat bread without salt.", "Ekmeği tuzsuz yerim.", "without"),
        ("We cannot go without you.", "Sensiz gidemeyiz.", "without"),
        ("My head hurts today.", "Bugün başım ağrıyor.", "head"),
        ("My eye hurts.", "Gözüm acıyor.", "eye"),
        ("My body hurts.", "Vücudum ağrıyor.", "body"),
        ("I have pain in my hand.", "Elimde ağrı var.", "pain"),
        ("Are you well today?", "Bugün iyi misin?", "well"),
        ("I feel sick today.", "Bugün hasta hissediyorum.", "sick"),
        ("Show me your hand.", "Bana elini göster.", "hand"),
        ("Show me your left hand.", "Bana sol elini göster.", "left"),
        ("Wash your face now.", "Şimdi yüzünü yıka.", "face"),
        ("I cannot answer this question.", "Bu soruyu cevaplayamıyorum.", "answer"),
        ("Do you know the answer?", "Cevabı biliyor musun?", "know"),
        ("Tell me the answer, please.", "Lütfen bana cevabı söyle.", "tell"),
        ("I think this is easy.", "Bence bu kolay.", "easy"),
        ("I think this is hard.", "Bence bu zor.", "hard"),
        ("This word is easy.", "Bu kelime kolay.", "word"),
        ("This word is different.", "Bu kelime farklı.", "different"),
        ("We read the same book.", "Aynı kitabı okuyoruz.", "same"),
        ("Can you change the time?", "Zamanı değiştirebilir misin?", "change"),
        ("We start work in the morning.", "Sabah işe başlıyoruz.", "start"),
        ("We finish work in the evening.", "Akşam işi bitiriyoruz.", "finish"),
        ("Try to understand me.", "Beni anlamaya çalış.", "try"),
        ("Say that word again.", "Şu kelimeyi tekrar söyle.", "again"),
        ("I wake up at six.", "Altıda uyanıyorum.", "wake up"),
        ("Do not leave me here.", "Beni burada bırakma.", "leave"),
        ("We leave school at four.", "Okuldan dörtte ayrılıyoruz.", "leave"),
        ("I hear a bird.", "Bir kuş duyuyorum.", "hear"),
        ("Do you hear the bus?", "Otobüsü duyuyor musun?", "hear"),
        ("Look up, please.", "Lütfen yukarı bak.", "up"),
        ("Put the bag down.", "Çantayı aşağı koy.", "down"),
        ("I also want water.", "Ben de su istiyorum.", "also"),
        ("Come too, please.", "Lütfen sen de gel.", "too"),
        ("Excuse me, can you help me?", "Affedersiniz, bana yardım edebilir misiniz?", "excuse me"),
        ("Sorry, I do not understand.", "Üzgünüm, anlamıyorum.", "sorry"),
        ("Goodbye, see you tomorrow.", "Hoşçakal, yarın görüşürüz.", "goodbye"),
        ("See you this evening.", "Bu akşam görüşürüz.", "later"),
        ("Have a good week.", "İyi haftalar.", "week"),
        ("I stay here for one year.", "Bir yıl burada kalıyorum.", "year"),
        ("We have a good month.", "Güzel bir ay geçiriyoruz.", "month"),
        ("My watch is black.", "Kol saatim siyah.", "watch"),
    ]
    for en, tr, kw in extra_natural:
        _add(out, seen, en, tr, kw)

    # 16. Katman 3: Unit 3-6 Ileri, Bilesik ve Uzun Pre-A1 Cumleleri
    # 16A. Zitlik baglacli (but) bilesik cumleler
    state_clauses_1 = [
        ("I am tired today", "Bugün yorgunum", "today"),
        ("I am tired now", "Şimdi yorgunum", "tired"),
        ("I am busy today", "Bugün meşgulüm", "busy"),
        ("I am busy now", "Şimdi meşgulüm", "busy"),
        ("I am hungry now", "Şimdi açım", "hungry"),
        ("I am hungry today", "Bugün açım", "hungry"),
        ("I am sick today", "Bugün hastayım", "sick"),
        ("I am sad today", "Bugün üzgünüm", "sad"),
    ]
    state_clauses_2 = [
        ("I need to finish my work.", "işimi bitirmem gerekiyor.", "finish"),
        ("I want to read a book at home.", "evde bir kitap okumak istiyorum.", "book"),
        ("I want to walk in the park.", "parkta yürümek istiyorum.", "park"),
        ("I can help my mother at home.", "evde anneme yardım edebilirim.", "help"),
        ("I need to study for my class.", "dersim için çalışmam gerekiyor.", "study"),
        ("I want to eat dinner with my family.", "ailemle akşam yemeği yemek istiyorum.", "dinner"),
        ("I need to go to the market now.", "şimdi markete gitmem gerekiyor.", "market"),
        ("I want to speak with my teacher.", "öğretmenimle konuşmak istiyorum.", "speak"),
        ("I am happy to be here with you.", "seninle burada olduğum için mutluyum.", "happy"),
        ("I feel well in the morning.", "sabah iyi hissediyorum.", "morning"),
    ]
    for en1, tr1, kw1 in state_clauses_1:
        for en2, tr2, kw2 in state_clauses_2:
            if "tired" in en1 and "finish" not in en2 and "walk" not in en2 and "read" not in en2 and "study" not in en2 and "help" not in en2 and "happy" not in en2:
                continue
            if "sick" in en1 and ("park" in en2 or "market" in en2 or "dinner" in en2 or "morning" in en2):
                continue
            if "hungry" in en1 and ("morning" in en2 or "park" in en2 or "teacher" in en2 or "study" in en2):
                continue
            _add(out, seen, f"{en1}, but {en2}", f"{tr1}, ama {tr2}", kw2)

    pref_contrasts = [
        ("I like tea in the morning", "Sabah çay severim", "my sister likes hot coffee", "kız kardeşim sıcak kahve sever", "morning"),
        ("I like hot soup for dinner", "Akşam yemeğinde sıcak çorba severim", "my brother likes cold water", "erkek kardeşim soğuk su sever", "soup"),
        ("I want bread and cheese now", "Şimdi ekmek ve peynir istiyorum", "my friend wants fruit and milk", "arkadaşım meyve ve süt istiyor", "cheese"),
        ("I want to eat fish today", "Bugün balık yemek istiyorum", "my father wants chicken and rice", "babam tavuk ve pilav istiyor", "fish"),
        ("I like meat and rice for dinner", "Akşam yemeğinde et ve pilav severim", "my mother likes soup and bread", "annem çorba ve ekmek sever", "meat"),
        ("I drink hot tea in the evening", "Akşam sıcak çay içerim", "my friend drinks cold juice", "arkadaşım soğuk meyve suyu içer", "evening"),
        ("I want to walk in the park", "Parkta yürümek istiyorum", "my brother wants to stay at home", "erkek kardeşim evde kalmak istiyor", "park"),
        ("I need a new notebook for school", "Okul için yeni bir defter gerekiyor", "I do not have enough money", "yeterli param yok", "money"),
        ("I want to buy this black watch", "Bu siyah kol saatini almak istiyorum", "I do not have money today", "bugün param yok", "watch"),
        ("My house is small and old", "Evim küçük ve eski", "it is near the city park", "şehir parkının yakınında", "near"),
        ("The market is near my school", "Market okulumun yakınında", "the hospital is far from here", "hastane buradan uzak", "from"),
        ("This book is very long and hard", "Bu kitap çok uzun ve zor", "I want to read it again", "onu tekrar okumak istiyorum", "again"),
        ("This word is easy for me", "Bu kelime benim için kolay", "that word is very hard", "şu kelime çok zor", "word"),
        ("I can read this question fast", "Bu soruyu hızlı okuyabiliyorum", "I cannot find the right answer", "doğru cevabı bulamıyorum", "answer"),
        ("I can hear the bus near my street", "Sokağımın yakınında otobüsü duyabiliyorum", "I cannot see it now", "şimdi onu göremiyorum", "hear"),
        ("My mother can cook good chicken soup", "Annem güzel tavuk çorbası pişirebilir", "I cannot cook dinner well", "ben güzel akşam yemeği pişiremem", "cook"),
        ("I can understand my teacher at school", "Okulda öğretmenimi anlayabiliyorum", "I cannot speak very fast now", "şimdi çok hızlı konuşamıyorum", "understand"),
        ("I can buy bread at the shop", "Dükkandan ekmek alabiliyorum", "I cannot pay without money", "parasız ödeme yapamıyorum", "pay"),
        ("I can open the door with my hand", "Kapıyı elimle açabiliyorum", "I cannot close the big window", "büyük pencereyi kapatamıyorum", "window"),
        ("I can wake up fast in the morning", "Sabah hızlı uyanabiliyorum", "my sister likes to sleep more", "kız kardeşim daha fazla uyumayı sever", "wake up"),
        ("I want to go to the city today", "Bugün şehre gitmek istiyorum", "I do not have free time now", "şimdi boş vaktim yok", "free"),
        ("My father is busy in the afternoon", "Babam öğleden sonra meşgul", "he is free in the evening", "akşam boş", "afternoon"),
    ]
    for en1, tr1, en2, tr2, kw in pref_contrasts:
        _add(out, seen, f"{en1}, but {en2}.", f"{tr1}, ama {tr2}.", kw)

    # 16B. with + aile/arkadas + etkinlik + zaman (Unit 3-6)
    companions = [
        ("with my mother", "annemle", "mother"),
        ("with my father", "babamla", "father"),
        ("with my sister", "kız kardeşimle", "sister"),
        ("with my brother", "erkek kardeşimle", "brother"),
        ("with my friend", "arkadaşımla", "friend"),
        ("with my family", "ailemle", "family"),
    ]
    group_activities = [
        ("I walk in the park", "parkta yürüyorum", "park", ("today", "tomorrow", "in the morning", "in the afternoon", "in the evening")),
        ("We walk in the park", "parkta yürüyoruz", "park", ("today", "tomorrow", "in the morning", "in the afternoon", "in the evening")),
        ("I go to the market", "markete gidiyorum", "market", ("today", "tomorrow", "in the morning", "in the afternoon")),
        ("I go to the shop", "dükkana gidiyorum", "shop", ("today", "tomorrow", "in the afternoon", "in the evening")),
        ("I eat dinner in the kitchen", "mutfakta akşam yemeği yiyorum", "dinner", ("today", "tomorrow", "in the evening")),
        ("I eat breakfast at home", "evde kahvaltı yapıyorum", "breakfast", ("today", "tomorrow", "in the morning")),
        ("I study at school", "okulda ders çalışıyorum", "study", ("today", "tomorrow", "in the morning", "in the afternoon")),
        ("I stay at home", "evde kalıyorum", "stay", ("today", "tomorrow", "in the evening", "at night")),
        ("I go to the city", "şehre gidiyorum", "city", ("today", "tomorrow", "in the morning", "in the afternoon")),
        ("I read a book in my room", "odamda kitap okuyorum", "read", ("in the afternoon", "in the evening", "at night")),
    ]
    time_tr_map = {
        "today": ("today", "bugün"),
        "tomorrow": ("tomorrow", "yarın"),
        "in the morning": ("morning", "sabah"),
        "in the afternoon": ("afternoon", "öğleden sonra"),
        "in the evening": ("evening", "akşam"),
        "at night": ("night", "gece"),
    }
    for comp_en, comp_tr, comp_kw in companions:
        for act_en, act_tr, act_kw, allowed_times in group_activities:
            # 'We walk with my family' yerine dogal 'I walk with my family'
            if act_en.startswith("We ") and comp_kw == "family":
                continue
            for t_en in allowed_times:
                t_kw, t_tr = time_tr_map[t_en]
                if t_kw == "night" and act_kw in ("park", "market", "shop"):
                    continue
                _add(
                    out,
                    seen,
                    f"{act_en} {comp_en} {t_en}.",
                    f"{_cap(t_tr)} {comp_tr} {act_tr}.",
                    t_kw,
                )

    # 16C. want to / need to + alisveris / amac (for + and, Unit 4-6)
    shop_subjects = [
        ("I want to buy", "almak istiyorum", "want"),
        ("I need to buy", "almam gerekiyor", "need"),
        ("We need to buy", "almamız gerekiyor", "buy"),
        ("My mother wants to buy", "Annem almak istiyor", "mother"),
        ("My father wants to buy", "Babam almak istiyor", "father"),
    ]
    shop_bundles = [
        ("bread and milk", "ekmek ve süt", "for breakfast", "kahvaltı için", "at the market", "marketten", "breakfast"),
        ("eggs and cheese", "yumurta ve peynir", "for breakfast", "kahvaltı için", "at the market", "marketten", "cheese"),
        ("meat and rice", "et ve pilav", "for dinner", "akşam yemeği için", "at the market", "marketten", "rice"),
        ("chicken and soup", "tavuk ve çorba", "for dinner", "akşam yemeği için", "at the shop", "dükkandan", "chicken"),
        ("fish and bread", "balık ve ekmek", "for dinner", "akşam yemeği için", "at the market", "marketten", "fish"),
        ("apples and bananas", "elma ve muz", "for my friend", "arkadaşım için", "at the market", "marketten", "banana"),
        ("fruit and juice", "meyve ve meyve suyu", "for my family", "ailem için", "at the shop", "dükkandan", "juice"),
        ("tea and sugar", "çay ve şeker", "for my mother", "annem için", "at the shop", "dükkandan", "sugar"),
        ("soap and a towel", "sabun ve havlu", "for the bathroom", "banyo için", "at the market", "marketten", "towel"),
        ("a notebook and a pen", "bir defter ve tükenmez kalem", "for school", "okul için", "at the shop", "dükkandan", "notebook"),
        ("a pencil and an eraser", "bir kurşun kalem ve silgi", "for my class", "sınıfım için", "at the shop", "dükkandan", "eraser"),
        ("a ruler and paper", "bir cetvel ve kağıt", "for the student", "öğrenci için", "at the shop", "dükkandan", "ruler"),
    ]
    shop_times = [
        ("today", "bugün", "today"),
        ("tomorrow", "yarın", "tomorrow"),
        ("in the morning", "sabah", "morning"),
        ("in the afternoon", "öğleden sonra", "afternoon"),
    ]
    for s_en, s_tr, _s_kw in shop_subjects:
        for obj_en, obj_tr, purp_en, purp_tr, place_en, place_tr, kw in shop_bundles:
            # Sadece 2 zaman sec ki cok fazla tekrara dusmeden cesitli kalsin
            for t_en, t_tr, t_kw in shop_times[:2]:
                if s_tr.startswith("Annem") or s_tr.startswith("Babam"):
                    subj_word, verb_part = s_tr.split(" ", 1)
                    tr_sent = f"{subj_word} {t_tr} {purp_tr} {place_tr} {obj_tr} {verb_part}."
                else:
                    tr_sent = f"{_cap(t_tr)} {purp_tr} {place_tr} {obj_tr} {s_tr}."
                _add(
                    out,
                    seen,
                    f"{s_en} {obj_en} {purp_en} {place_en} {t_en}.",
                    tr_sent,
                    t_kw if t_kw in ("today", "tomorrow") else kw,
                )

    # 16D. Unit 5-6 gunluk hayat, hikaye ve diyalog cumleleri (9-14 kelime)
    long_unit_5_6: list[tuple[str, str, str]] = [
        ("I wake up in the morning, wash my face, and eat breakfast.", "Sabah uyanıyorum, yüzümü yıkıyorum ve kahvaltı yapıyorum.", "wake up"),
        ("We eat bread, cheese, and eggs with hot tea for breakfast today.", "Bugün kahvaltıda sıcak çayla ekmek, peynir ve yumurta yiyoruz.", "cheese"),
        ("My mother cooks chicken, rice, and hot soup for dinner in the evening.", "Annem akşam yemeği için tavuk, pilav ve sıcak çorba pişiriyor.", "cook"),
        ("Can you come to the park with my brother in the afternoon?", "Öğleden sonra erkek kardeşimle parka gelebilir misin?", "afternoon"),
        ("Excuse me, I am new in this city and cannot find the hospital.", "Affedersiniz, bu şehirde yeniyim ve hastaneyi bulamıyorum.", "hospital"),
        ("Sorry, I do not understand this word, can you say it again?", "Üzgünüm, bu kelimeyi anlamıyorum, tekrar söyleyebilir misin?", "understand"),
        ("Please listen to the teacher, read the question, and write your answer.", "Lütfen öğretmeni dinle, soruyu oku ve cevabını yaz.", "question"),
        ("I need to change my phone, but I do not have enough money.", "Telefonumu değiştirmem gerekiyor ama yeterli param yok.", "change"),
        ("We leave home in the morning and walk fast to the school bus.", "Sabah evden ayrılıyoruz ve okul otobüsüne hızlı yürüyoruz.", "leave"),
        ("The teacher says this question is easy, but I think it is hard.", "Öğretmen bu sorunun kolay olduğunu söylüyor ama bence zor.", "think"),
        ("Can you show me the right road from the market to the park?", "Bana marketten parka giden doğru yolu gösterebilir misin?", "road"),
        ("I want to call my friend now, but my phone is not here.", "Şimdi arkadaşımı aramak istiyorum ama telefonum burada değil.", "call"),
        ("Turn on the computer in my room, please, I need to work now.", "Lütfen odamdaki bilgisayarı aç, şimdi çalışmam gerekiyor.", "turn on"),
        ("Please turn off the computer and close the window in the evening.", "Lütfen akşam bilgisayarı kapat ve pencereyi kapa.", "turn off"),
        ("I see a small dog and a white cat near the park door.", "Park kapısının yakınında küçük bir köpek ve beyaz bir kedi görüyorum.", "cat"),
        ("There is a blue bird in the park, and I can hear it.", "Parkta mavi bir kuş var ve onu duyabiliyorum.", "bird"),
        ("Wait for me near the school street, I am on the bus now.", "Okul sokağının yakınında beni bekle, şimdi otobüsteyim.", "street"),
        ("My sister and I live in a clean house near the big park.", "Kız kardeşim ve ben büyük parkın yakınında temiz bir evde yaşıyoruz.", "park"),
        ("I also want a glass of cold juice and some fruit today.", "Bugün ben de bir bardak soğuk meyve suyu ve biraz meyve istiyorum.", "also"),
        ("Do you want hot tea, cold water, or orange juice in the afternoon?", "Öğleden sonra sıcak çay, soğuk su mu yoksa portakal suyu mu istiyorsun?", "juice"),
        ("My head and my eye hurt today, and I need some medicine.", "Bugün başım ve gözüm ağrıyor ve biraz ilaca ihtiyacım var.", "medicine"),
        ("The doctor is very busy at the hospital in the morning today.", "Doktor bugün sabah hastanede çok meşgul.", "doctor"),
        ("We start our class in the morning and finish in the afternoon.", "Dersimize sabah başlıyoruz ve öğleden sonra bitiriyoruz.", "start"),
        ("I try to speak with my friend in class, and I learn fast.", "Sınıfta arkadaşımla konuşmaya çalışıyorum ve hızlı öğreniyorum.", "try"),
        ("We read the same book at school, but our answers are different.", "Okulda aynı kitabı okuyoruz ama cevaplarımız farklı.", "different"),
        ("Tell me the same answer again, please, I cannot hear you well.", "Lütfen aynı cevabı bana tekrar söyle, seni iyi duyamıyorum.", "tell"),
        ("Please ask the teacher your question now, she is free for you.", "Lütfen şimdi öğretmenine sorunu sor, senin için boş.", "ask"),
        ("I know the right answer, and I want to tell the teacher.", "Doğru cevabı biliyorum ve öğretmene söylemek istiyorum.", "know"),
        ("My father leaves work in the evening and takes the bus home.", "Babam akşam işten ayrılıyor ve otobüsle eve gidiyor.", "leave"),
        ("We need to clean the kitchen table and wash the dirty plates.", "Mutfak masasını temizlememiz ve kirli tabakları yıkamamız gerekiyor.", "dirty"),
        ("Put the clean spoon, fork, and knife on the table for dinner.", "Akşam yemeği için temiz kaşık, çatal ve bıçağı masaya koy.", "knife"),
        ("My friend likes cold milk without sugar, but I want hot tea.", "Arkadaşım şekersiz soğuk sütü sever ama ben sıcak çay istiyorum.", "without"),
        ("I cannot find my black watch in the park, can you help me?", "Siyah kol saatimi parkta bulamıyorum, bana yardım edebilir misin?", "watch"),
        ("Hold my bag and my notebook, please, I need to wash my hands.", "Lütfen çantamı ve defterimi tut, ellerimi yıkamam gerekiyor.", "hold"),
        ("Bring your blue pen, your ruler, and your eraser to class tomorrow.", "Yarın sınıfa mavi tükenmez kalemini, cetvelini ve silgini getir.", "bring"),
        ("Can I use your phone to call my mother at home now?", "Şimdi evdeki annemi aramak için telefonunu kullanabilir miyim?", "phone"),
        ("This bag is very old and dirty, but my new bag is clean.", "Bu çanta çok eski ve kirli ama yeni çantam temiz.", "clean"),
        ("We eat lunch at school and talk with our teacher in the afternoon.", "Öğleden sonra okulda öğle yemeği yiyoruz ve öğretmenimizle konuşuyoruz.", "lunch"),
        ("Our family stays at home at night and reads a good book.", "Ailemiz gece evde kalıyor ve güzel bir kitap okuyor.", "night"),
        ("I stay in this big city for one year with my family.", "Ailemle bir yıl boyunca bu büyük şehirde kalıyorum.", "year"),
        ("We have a free day tomorrow, and we want to walk far.", "Yarın boş günümüz var ve uzağa yürümek istiyoruz.", "tomorrow"),
        ("Look up at the blue bird and look down at the small cat.", "Yukarıdaki mavi kuşa ve aşağıdaki küçük kediye bak.", "down"),
        ("Show me your left hand and tell me where the pain is.", "Bana sol elini göster ve ağrının nerede olduğunu söyle.", "left"),
        ("I feel well today, too, and I am ready to start work.", "Bugün ben de iyi hissediyorum ve işe başlamaya hazırım.", "ready"),
        ("We need to pay for the fruit, bread, and milk at the market.", "Markette meyve, ekmek ve sütün parasını ödememiz gerekiyor.", "pay"),
        ("How much money do you need for a new computer and phone?", "Yeni bir bilgisayar ve telefon için ne kadar paraya ihtiyacın var?", "computer"),
        ("That yellow bus is very slow, but this green car is fast.", "Şu sarı otobüs çok yavaş ama bu yeşil araba hızlı.", "yellow"),
        ("My brother wants to run in the park with his big dog.", "Erkek kardeşim büyük köpeğiyle parkta koşmak istiyor.", "dog"),
        ("I can see three green apples and two yellow bananas on the table.", "Masanın üstünde üç yeşil elma ve iki sarı muz görebiliyorum.", "green"),
        ("We have five boys, four girls, and one teacher in our class.", "Sınıfımızda beş erkek çocuk, dört kız çocuk ve bir öğretmen var.", "five"),
        ("I need seven plates, eight glasses, and nine spoons for dinner today.", "Bugün akşam yemeği için yedi tabak, sekiz bardak ve dokuz kaşığa ihtiyacım var.", "seven"),
        ("This month and this week are very busy for my big family.", "Bu ay ve bu hafta büyük ailem için çok meşgul.", "month"),
        ("Goodbye, my friend, have a good afternoon and see you tomorrow morning.", "Hoşçakal arkadaşım, iyi öğleden sonralar ve yarın sabah görüşürüz.", "goodbye"),
        ("Thank you for your help today, I can finish my work now.", "Bugünkü yardımın için teşekkür ederim, şimdi işimi bitirebilirim.", "thank you"),
        ("Come to my room later, please, I want to show you my picture.", "Lütfen daha sonra odama gel, sana resmimi göstermek istiyorum.", "later"),
        ("I am happy to speak with you today, and I understand you well.", "Bugün seninle konuştuğum için mutluyum ve seni iyi anlıyorum.", "speak"),
    ]
    for en, tr, kw in long_unit_5_6:
        _add(out, seen, en, tr, kw)

    return out
