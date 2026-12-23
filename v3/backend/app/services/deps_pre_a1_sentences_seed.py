from __future__ import annotations

import re
from typing import Sequence

from app.services.practice_service import IRREGULAR_INFLECTIONS, PHRASE_INFLECTIONS

"""
DEPS Pre-A1 (300 kelime, 6 unite) icin %100 dogal Ingilizce + Turkce statik cumle havuzu.
Kurallar:
- Sifir kisaltma / kesme isareti (' veya ’ kullanilmaz: do not, I am not vb.).
- Yalnizca deps_pre_a1.csv icindeki 300 kelime (ve standart -s/-es/-ies, an->a cekimleri) kullanilir.
- DEPS A1'e ait yardimci fiiller (does, has, did, was, were, will, would) ve tekil 'am' yasaktir.
"""

FORBIDDEN_PRE_A1_TOKENS: frozenset[str] = frozenset(
    {"does", "has", "did", "was", "were", "will", "would", "am"}
)

UNLOCK_THRESHOLDS: dict[int, int] = {
    10: 8,
    20: 22,
    50: 55,
    100: 110,
    150: 165,
    200: 220,
    250: 265,
}

DEPS_PRE_A1_SENTENCES_POOL: list[tuple[str, str, str]] = [
    # =========================================================================
    # UNITE 1 (Kelime 1..50)
    # =========================================================================
    ("I want water.", "Su istiyorum.", "water"),
    ("I want food.", "Yiyecek istiyorum.", "food"),
    ("You want water.", "Sen su istiyorsun.", "water"),
    ("You want food.", "Sen yiyecek istiyorsun.", "food"),
    ("I have water.", "Suyum var.", "water"),
    ("I have food.", "Yiyeceğim var.", "food"),
    ("You have water.", "Senin suyun var.", "water"),
    ("Hello, I want water.", "Merhaba, su istiyorum.", "hello"),
    ("Hi, I want food.", "Selam, yiyecek istiyorum.", "hi"),
    ("Yes, I have water.", "Evet, suyum var.", "yes"),
    ("No, I have food.", "Hayır, yiyeceğim var.", "no"),
    ("Give me water.", "Bana su ver.", "give"),
    ("Give me food.", "Bana yiyecek ver.", "food"),
    ("Take this.", "Bunu al.", "take"),
    ("Take this water.", "Bu suyu al.", "take"),
    ("Do not take this.", "Bunu alma.", "not"),
    ("I do not want this.", "Bunu istemiyorum.", "want"),
    ("You do not have food.", "Yiyeceğin yok.", "have"),
    ("I do not have water.", "Suyum yok.", "water"),
    ("What do you want?", "Ne istiyorsun?", "what"),
    ("What do you have?", "Neyin var?", "what"),
    ("Not me.", "Ben değil.", "me"),
    ("Give me this food.", "Bana bu yiyeceği ver.", "give"),
    ("Do not give me this.", "Bana bunu verme.", "do"),
    ("I am good.", "İyiyim.", "good"),
    ("I am not bad.", "Kötü değilim.", "bad"),
    ("Go home.", "Eve git.", "go"),
    ("Come here.", "Buraya gel.", "come"),
    ("Where do you go?", "Nereye gidiyorsun?", "where"),
    ("Do not go there.", "Oraya gitme.", "there"),
    ("Stay here.", "Burada kal.", "stay"),
    ("Stay home.", "Evde kal.", "home"),
    ("I want to go home.", "Eve gitmek istiyorum.", "home"),
    ("I want to sleep.", "Uyumak istiyorum.", "sleep"),
    ("Go to bed.", "Yatağa git.", "bed"),
    ("Do not sleep here.", "Burada uyuma.", "sleep"),
    ("You are tired.", "Yorgunsun.", "tired"),
    ("You are not tired.", "Yorgun değilsin.", "you are"),
    ("I am tired.", "Ben yorgunum.", "I am"),
    ("You are good.", "Sen iyisin.", "you are"),
    ("I go to my house.", "Evime gidiyorum.", "house"),
    ("Give me my bag.", "Bana çantamı ver.", "bag"),
    ("Do not take my bag.", "Çantamı alma.", "my"),
    ("I have a pen.", "Bir tükenmez kalemim var.", "pen"),
    ("Give me a pencil.", "Bana bir kurşun kalem ver.", "pencil"),
    ("Take my notebook.", "Defterimi al.", "notebook"),
    ("I want paper.", "Kağıt istiyorum.", "paper"),
    ("Write this, please.", "Lütfen bunu yaz.", "write"),
    ("Open the door, please.", "Lütfen kapıyı aç.", "door"),
    ("Close the door.", "Kapıyı kapat.", "close"),
    ("Open the window, please.", "Lütfen pencereyi aç.", "window"),
    ("Do not close the window.", "Pencereyi kapatma.", "window"),
    ("I like this house.", "Bu evi seviyorum.", "like"),
    ("I like my bed.", "Yatağımı seviyorum.", "bed"),
    ("Read this book, please.", "Lütfen bu kitabı oku.", "book"),
    ("I read a good book.", "İyi bir kitap okuyorum.", "read"),
    ("Come home, please.", "Lütfen eve gel.", "please"),
    ("Take a book, please.", "Lütfen bir kitap al.", "a"),
    ("Look! I have a book.", "Bak! Bir kitabım var.", "book"),
    ("Give me the paper, please.", "Lütfen bana kağıdı ver.", "the"),

    # =========================================================================
    # UNITE 2 (Kelime 51..100)
    # =========================================================================
    ("Thanks, I am good.", "Teşekkürler, iyiyim.", "thanks"),
    ("Thank you, my friend.", "Teşekkür ederim, arkadaşım.", "friend"),
    ("Thank you, I like this.", "Teşekkür ederim, bunu beğendim.", "thank you"),
    ("What is this?", "Bu nedir?", "is"),
    ("What is my name?", "Benim adım ne?", "name"),
    ("Who is he?", "O kim?", "who"),
    ("Who is she?", "O kim?", "who"),
    ("He is a good man.", "O iyi bir adam.", "man"),
    ("She is a nice woman.", "O hoş bir kadın.", "woman"),
    ("He is a boy.", "O bir erkek çocuk.", "boy"),
    ("She is a girl.", "O bir kız çocuk.", "girl"),
    ("This house is big.", "Bu ev büyük.", "big"),
    ("My bag is small.", "Çantam küçük.", "small"),
    ("He is not tired.", "O yorgun değil.", "he is"),
    ("She is very nice.", "O çok hoş.", "she is"),
    ("It is my pen.", "O benim kalemim.", "it is"),
    ("It is not mine.", "O benimki değil.", "mine"),
    ("This book is mine.", "Bu kitap benimki.", "mine"),
    ("The pen is red.", "Kalem kırmızı.", "red"),
    ("The notebook is blue.", "Defter mavi.", "blue"),
    ("This water is very good.", "Bu su çok iyi.", "very"),
    ("Look, it is a boy.", "Bak, o bir erkek çocuk.", "look"),
    ("I see a big house.", "Büyük bir ev görüyorum.", "see"),
    ("I need help.", "Yardıma ihtiyacım var.", "need"),
    ("Help me, please.", "Lütfen bana yardım et.", "help"),
    ("Stop here, please.", "Lütfen burada dur.", "stop"),
    ("Do not stop.", "Durma.", "stop"),
    ("Give me one apple.", "Bana bir elma ver.", "one"),
    ("I have two books.", "İki kitabım var.", "two"),
    ("Take three pens.", "Üç kalem al.", "three"),
    ("I eat bread.", "Ekmek yiyorum.", "bread"),
    ("I want bread and water.", "Ekmek ve su istiyorum.", "and"),
    ("He eats an apple.", "O bir elma yiyor.", "apple"),
    ("She likes bananas.", "O muz sever.", "banana"),
    ("I am hungry.", "Ben açım.", "hungry"),
    ("I drink water.", "Su içiyorum.", "drink"),
    ("Do you want tea or coffee?", "Çay mı kahve mi istiyorsun?", "or"),
    ("I drink hot tea.", "Sıcak çay içiyorum.", "tea"),
    ("I like cold coffee.", "Soğuk kahve severim.", "coffee"),
    ("Give me cold milk, please.", "Lütfen bana soğuk süt ver.", "milk"),
    ("I am very thirsty.", "Çok susadım.", "thirsty"),
    ("This food is hot.", "Bu yemek sıcak.", "hot"),
    ("The water is cold.", "Su soğuk.", "cold"),
    ("Ok, I come here.", "Tamam, buraya geliyorum.", "ok"),
    ("Put the book on the table.", "Kitabı masanın üstüne koy.", "table"),
    ("Put my bag on the chair.", "Çantamı sandalyenin üstüne koy.", "put"),
    ("Sit on this chair, please.", "Lütfen bu sandalyeye otur.", "chair"),
    ("Sit here, please.", "Lütfen buraya otur.", "sit"),
    ("Look at me.", "Bana bak.", "look"),
    ("He is hungry.", "O aç.", "he"),
    ("She is thirsty.", "O susamış.", "she"),
    ("It is very small.", "O çok küçük.", "it"),
    ("I like it.", "Onu seviyorum.", "it"),
    ("Take it, please.", "Lütfen onu al.", "it"),
    ("I see a red apple on the table.", "Masanın üstünde kırmızı bir elma görüyorum.", "apple"),
    ("I need one big bag.", "Bir büyük çantaya ihtiyacım var.", "need"),

    # =========================================================================
    # UNITE 3 (Kelime 101..150)
    # =========================================================================
    ("Stand here, please.", "Lütfen burada dur.", "stand"),
    ("I make breakfast.", "Kahvaltı hazırlıyorum.", "breakfast"),
    ("She makes lunch.", "O öğle yemeği hazırlıyor.", "lunch"),
    ("We eat dinner.", "Akşam yemeği yiyoruz.", "dinner"),
    ("Mother is in the kitchen.", "Anne mutfakta.", "kitchen"),
    ("Look in the box.", "Kutunun içine bak.", "box"),
    ("Your bag is in my room.", "Çantan benim odamda.", "room"),
    ("Open your book now.", "Şimdi kitabını aç.", "now"),
    ("This red pen is yours.", "Bu kırmızı kalem seninki.", "yours"),
    ("Wait here, please.", "Lütfen burada bekle.", "wait"),
    ("I do not have time now.", "Şimdi zamanım yok.", "time"),
    ("I want that blue bag.", "Şu mavi çantayı istiyorum.", "that"),
    ("Use this spoon, please.", "Lütfen bu kaşığı kullan.", "spoon"),
    ("Give me a clean plate.", "Bana temiz bir tabak ver.", "plate"),
    ("Put the fork on the plate.", "Çatalı tabağın üstüne koy.", "fork"),
    ("I want a cup of tea.", "Bir fincan çay istiyorum.", "cup"),
    ("Give me a glass of milk.", "Bana bir bardak süt ver.", "glass"),
    ("Take this knife, please.", "Lütfen bu bıçağı al.", "knife"),
    ("Do you want sugar in your tea?", "Çayında şeker ister misin?", "sugar"),
    ("Put salt on the food.", "Yemeğin üstüne tuz koy.", "salt"),
    ("I love my family.", "Ailemi seviyorum.", "love"),
    ("My mother is very nice.", "Annem çok hoş biri.", "mother"),
    ("My father is at home.", "Babam evde.", "father"),
    ("He is my son.", "O benim oğlum.", "son"),
    ("She is my daughter.", "O benim kızım.", "daughter"),
    ("My sister is in her room.", "Kız kardeşim odasında.", "sister"),
    ("My brother is at school.", "Erkek kardeşim okulda.", "brother"),
    ("This is his notebook.", "Bu onun defteri.", "his"),
    ("This bag is hers.", "Bu çanta onunki.", "hers"),
    ("We love our school.", "Okulumuzu seviyoruz.", "our"),
    ("We are very happy.", "Çok mutluyuz.", "we are"),
    ("I am hungry, but I am happy.", "Açım ama mutluyum.", "but"),
    ("Do not be sad.", "Üzgün olma.", "sad"),
    ("They are my friends.", "Onlar benim arkadaşlarım.", "they are"),
    ("Their house is big.", "Onların evi büyük.", "their"),
    ("We play with our dog.", "Köpeğimizle oynuyoruz.", "play"),
    ("Come with me.", "Benimle gel.", "with"),
    ("They go to school.", "Onlar okula gidiyor.", "school"),
    ("He is at home now.", "O şimdi evde.", "at"),
    ("We make good food.", "İyi yemek yaparız.", "make"),
    ("She takes her bag.", "Çantasını alıyor.", "her"),
    ("I use a pen.", "Bir kalem kullanıyorum.", "use"),
    ("We live here.", "Burada yaşıyoruz.", "we"),
    ("They want water.", "Onlar su istiyor.", "they"),
    ("This is your chair.", "Bu senin sandalyen.", "your"),
    ("Wait for me, please.", "Lütfen beni bekle.", "wait"),
    ("A glass of water, please.", "Bir bardak su lütfen.", "of"),
    ("The spoon is in the cup.", "Kaşık fincanın içinde.", "in"),
    ("My family is very happy.", "Ailem çok mutlu.", "family"),
    ("I play with my brother.", "Erkek kardeşimle oynuyorum.", "brother"),
    ("She is in the kitchen.", "O mutfakta.", "kitchen"),
    ("Put the plate on the table.", "Tabağı masanın üstüne koy.", "plate"),
    ("Give me a fork and a knife.", "Bana bir çatal ve bir bıçak ver.", "fork"),
    ("I want a glass of water.", "Bir bardak su istiyorum.", "glass"),
    ("Do you like sugar in coffee?", "Kahvede şeker sever misin?", "sugar"),
    ("We have dinner at home.", "Evde akşam yemeği yeriz.", "dinner"),
    ("My sister is very happy.", "Kız kardeşim çok mutlu.", "sister"),
    ("They are in my room.", "Onlar benim odamda.", "they are"),
    ("He is not at school.", "O okulda değil.", "school"),
    ("That cup is mine.", "Şu fincan benimki.", "cup"),

    # =========================================================================
    # UNITE 4 (Kelime 151..200)
    # =========================================================================
    ("Are you ready?", "Hazır mısın?", "are"),
    ("Are they in the class?", "Onlar sınıfta mı?", "class"),
    ("Our teacher is very nice.", "Öğretmenimiz çok hoş.", "teacher"),
    ("She is a good student.", "O iyi bir öğrenci.", "student"),
    ("We learn fast.", "Hızlı öğreniyoruz.", "learn"),
    ("I study in my room.", "Odamda ders çalışıyorum.", "study"),
    ("Put the book on the desk.", "Kitabı sıranın üstüne koy.", "desk"),
    ("Look at the board, please.", "Lütfen tahtaya bak.", "board"),
    ("Give me an eraser, please.", "Lütfen bana bir silgi ver.", "eraser"),
    ("I need a ruler.", "Bir cetvele ihtiyacım var.", "ruler"),
    ("Call me now, please.", "Lütfen şimdi beni ara.", "call"),
    ("Where is my phone?", "Telefonum nerede?", "phone"),
    ("I use my computer.", "Bilgisayarımı kullanıyorum.", "computer"),
    ("This picture is very nice.", "Bu resim çok güzel.", "picture"),
    ("I go to work.", "İşe gidiyorum.", "work"),
    ("My father is very busy.", "Babam çok meşgul.", "busy"),
    ("This book is for you.", "Bu kitap senin için.", "for"),
    ("I live in this house.", "Bu evde yaşıyorum.", "live"),
    ("Can you help me?", "Bana yardım edebilir misin?", "can"),
    ("How are you?", "Nasılsın?", "how"),
    ("How much is this bag?", "Bu çanta ne kadar?", "much"),
    ("I drink tea without sugar.", "Çayı şekersiz içerim.", "without"),
    ("I do not have much money.", "Çok param yok.", "money"),
    ("We buy bread at the market.", "Marketten ekmek alırız.", "market"),
    ("I pay now.", "Şimdi ödüyorum.", "pay"),
    ("This shop is small.", "Bu dükkan küçük.", "shop"),
    ("I get a new book.", "Yeni bir kitap alıyorum.", "get"),
    ("I have four pens.", "Dört kalemim var.", "four"),
    ("We need five plates.", "Beş tabağa ihtiyacımız var.", "five"),
    ("I have six apples.", "Altı elmam var.", "six"),
    ("I feel very good.", "Çok iyi hissediyorum.", "feel"),
    ("My brother is sick.", "Erkek kardeşim hasta.", "sick"),
    ("The doctor is in the hospital.", "Doktor hastanede.", "doctor"),
    ("Take this medicine, please.", "Lütfen bu ilacı al.", "medicine"),
    ("She works at a hospital.", "O bir hastanede çalışıyor.", "hospital"),
    ("My hand hurts.", "Elim acıyor.", "hurt"),
    ("I have pain in my head.", "Başımda ağrı var.", "pain"),
    ("I am not well today.", "Bugün iyi değilim.", "well"),
    ("Wash your hands, please.", "Lütfen ellerini yıka.", "wash"),
    ("This room is very clean.", "Bu oda çok temiz.", "clean"),
    ("My hands are dirty.", "Ellerim kirli.", "dirty"),
    ("Wash your face with water.", "Yüzünü suyla yıka.", "face"),
    ("Give me the soap, please.", "Lütfen bana sabunu ver.", "soap"),
    ("Where is the clean towel?", "Temiz havlu nerede?", "towel"),
    ("I go to the bathroom.", "Banyoya gidiyorum.", "bathroom"),
    ("Where is the toilet, please?", "Tuvalet nerede, lütfen?", "toilet"),
    ("I have a new phone.", "Yeni bir telefonum var.", "new"),
    ("This table is very old.", "Bu masa çok eski.", "old"),
    ("I buy food at the shop.", "Dükkandan yiyecek alıyorum.", "buy"),
    ("How do you feel?", "Nasıl hissediyorsun?", "feel"),
    ("Are you busy now?", "Şimdi meşgul müsün?", "busy"),
    ("He is a good doctor.", "O iyi bir doktor.", "doctor"),
    ("Are we in the bathroom?", "Banyoda mıyız?", "bathroom"),
    ("Call your mother, please.", "Lütfen anneni ara.", "call"),
    ("She is at the market.", "O markette.", "market"),
    ("This phone is new.", "Bu telefon yeni.", "new"),
    ("My desk is old.", "Sıram eski.", "old"),
    ("Can we pay now?", "Şimdi ödeyebilir miyiz?", "pay"),
    ("The student is in class.", "Öğrenci sınıfta.", "student"),
    ("I study with my friend.", "Arkadaşımla ders çalışıyorum.", "study"),
    ("Look at my clean hands.", "Temiz ellerime bak.", "clean"),
    ("Where is the soap?", "Sabun nerede?", "soap"),
    ("I need four cups.", "Dört fincana ihtiyacım var.", "four"),
    ("Take five bananas, please.", "Lütfen beş muz al.", "five"),

    # =========================================================================
    # UNITE 5 (Kelime 201..250)
    # =========================================================================
    ("This apple is green.", "Bu elma yeşil.", "green"),
    ("I like that yellow banana.", "Şu sarı muzu seviyorum.", "yellow"),
    ("I walk to school.", "Okula yürüyerek gidiyorum.", "walk"),
    ("Do not run in the house.", "Evde koşma.", "run"),
    ("This car is very fast.", "Bu araba çok hızlı.", "fast"),
    ("That bus is slow.", "Şu otobüs yavaş.", "slow"),
    ("Our car is blue.", "Arabamız mavi.", "car"),
    ("The bus is here now.", "Otobüs şimdi burada.", "bus"),
    ("Look at the road.", "Yola bak.", "road"),
    ("This street is very clean.", "Bu cadde çok temiz.", "street"),
    ("I walk from home to school.", "Evden okula yürüyorum.", "from"),
    ("This city is very big.", "Bu şehir çok büyük.", "city"),
    ("We play in the park.", "Parkta oynuyoruz.", "park"),
    ("The school is near my house.", "Okul evimin yakınında.", "near"),
    ("The hospital is not far.", "Hastane uzak değil.", "far"),
    ("I cannot find my pen.", "Kalemimi bulamıyorum.", "find"),
    ("Do not lose your money.", "Paranı kaybetme.", "lose"),
    ("Bring me a glass of water.", "Bana bir bardak su getir.", "bring"),
    ("Hold this bag, please.", "Lütfen bu çantayı tut.", "hold"),
    ("I have seven books.", "Yedi kitabım var.", "seven"),
    ("We need eight chairs.", "Sekiz sandalyeye ihtiyacımız var.", "eight"),
    ("He is nine.", "O dokuz yaşında.", "nine"),
    ("Take ten pens.", "On kalem al.", "ten"),
    ("Can you change this?", "Bunu değiştirebilir misin?", "change"),
    ("We have the same bag.", "Aynı çantaya sahibiz.", "same"),
    ("This book is different.", "Bu kitap farklı.", "different"),
    ("This work is very easy.", "Bu iş çok kolay.", "easy"),
    ("That question is hard.", "Şu soru zor.", "hard"),
    ("My paper is white.", "Kağıdım beyaz.", "white"),
    ("I have a black bag.", "Siyah bir çantam var.", "black"),
    ("I want an orange.", "Bir portakal istiyorum.", "orange"),
    ("Are you free today?", "Bugün müsait misin?", "free"),
    ("You are right.", "Haklısın.", "right"),
    ("This answer is wrong.", "Bu cevap yanlış.", "wrong"),
    ("This road is very long.", "Bu yol çok uzun.", "long"),
    ("My pencil is short.", "Kurşun kalemim kısa.", "short"),
    ("We start now.", "Şimdi başlıyoruz.", "start"),
    ("I finish my work.", "İşimi bitiriyorum.", "finish"),
    ("I am ready to go.", "Gitmeye hazırım.", "ready"),
    ("Today is a good day.", "Bugün güzel bir gün.", "today"),
    ("Come here tomorrow.", "Yarın buraya gel.", "tomorrow"),
    ("Good morning, teacher.", "Günaydın öğretmenim.", "morning"),
    ("Good night, mother.", "İyi geceler anne.", "night"),
    ("Try again, please.", "Lütfen tekrar dene.", "try"),
    ("Say that again.", "Bunu tekrar söyle.", "again"),
    ("Can I have some water?", "Biraz su alabilir miyim?", "some"),
    ("I want more bread, please.", "Daha fazla ekmek istiyorum lütfen.", "more"),
    ("This food is enough for me.", "Bu yiyecek benim için yeterli.", "enough"),
    ("All my friends are here.", "Tüm arkadaşlarım burada.", "all"),
    ("I wake up in the morning.", "Sabah uyanıyorum.", "wake up"),
    ("Take a bus to the city.", "Şehre otobüse bin.", "city"),
    ("This green park is nice.", "Bu yeşil park güzel.", "park"),
    ("Walk with me, please.", "Lütfen benimle yürü.", "walk"),
    ("The black car is fast.", "Siyah araba hızlı.", "black"),
    ("My answer is right.", "Cevabım doğru.", "right"),
    ("I am free tomorrow.", "Yarın müsaitim.", "free"),
    ("Can I have more tea?", "Biraz daha çay alabilir miyim?", "more"),

    # =========================================================================
    # UNITE 6 (Kelime 251..300)
    # =========================================================================
    ("Have a nice day.", "İyi günler.", "day"),
    ("I work this week.", "Bu hafta çalışıyorum.", "week"),
    ("Come this afternoon, please.", "Lütfen bu öğleden sonra gel.", "afternoon"),
    ("Turn on the computer, please.", "Lütfen bilgisayarı aç.", "turn on"),
    ("Turn off your phone in class.", "Sınıfta telefonunu kapat.", "turn off"),
    ("We leave home in the morning.", "Sabah evden çıkıyoruz.", "leave"),
    ("We drink tea in the evening.", "Akşam çay içeriz.", "evening"),
    ("I stay here for one month.", "Bir ay burada kalıyorum.", "month"),
    ("This year is very good.", "Bu yıl çok iyi.", "year"),
    ("Do you hear me?", "Beni duyuyor musun?", "hear"),
    ("Listen to me, please.", "Lütfen beni dinle.", "listen"),
    ("Speak to me, please.", "Lütfen benimle konuş.", "speak"),
    ("We talk at school.", "Okulda konuşuyoruz.", "talk"),
    ("What do you say?", "Ne diyorsun?", "say"),
    ("Tell me your name, please.", "Lütfen bana adını söyle.", "tell"),
    ("Ask your teacher.", "Öğretmenine sor.", "ask"),
    ("Please answer this question.", "Lütfen bu soruyu cevapla.", "answer"),
    ("I have a question.", "Bir sorum var.", "question"),
    ("What is this word?", "Bu kelime ne?", "word"),
    ("I do not know.", "Bilmiyorum.", "know"),
    ("I think you are right.", "Bence haklısın.", "think"),
    ("Show me your picture, please.", "Lütfen bana resmini göster.", "show"),
    ("This is my new watch.", "Bu benim yeni kol saatim.", "watch"),
    ("My mother is a good cook.", "Annem iyi bir aşçıdır.", "cook"),
    ("I do not eat meat.", "Et yemiyorum.", "meat"),
    ("We eat chicken and rice.", "Tavuk ve pilav yiyoruz.", "chicken"),
    ("This fish is very good.", "Bu balık çok güzel.", "fish"),
    ("I eat one egg for breakfast.", "Kahvaltıda bir yumurta yerim.", "egg"),
    ("I like bread with cheese.", "Peynirli ekmeği severim.", "cheese"),
    ("Give me some rice, please.", "Lütfen bana biraz pilav ver.", "rice"),
    ("This hot soup is nice.", "Bu sıcak çorba güzel.", "soup"),
    ("I want to be a doctor.", "Doktor olmak istiyorum.", "be"),
    ("I am tired too.", "Ben de yorgunum.", "too"),
    ("Eat some fruit today.", "Bugün biraz meyve ye.", "fruit"),
    ("I drink cold apple juice.", "Soğuk elma suyu içiyorum.", "juice"),
    ("My dog is in the park.", "Köpeğim parkta.", "dog"),
    ("The cat sleeps on the bed.", "Kedi yatağın üstünde uyuyor.", "cat"),
    ("Look at that small bird.", "Şu küçük kuşa bak.", "bird"),
    ("My body is tired.", "Vücudum yorgun.", "body"),
    ("Wash your head and face.", "Başını ve yüzünü yıka.", "head"),
    ("My left eye hurts.", "Sol gözüm acıyor.", "eye"),
    ("Look to your left.", "Soluna bak.", "left"),
    ("Stand up, please.", "Lütfen ayağa kalk.", "up"),
    ("Sit down, please.", "Lütfen otur.", "down"),
    ("I also like tea.", "Ben de çay severim.", "also"),
    ("I understand you.", "Seni anlıyorum.", "understand"),
    ("I do not understand this word.", "Bu kelimeyi anlamıyorum.", "understand"),
    ("Sorry, I cannot come today.", "Üzgünüm, bugün gelemem.", "sorry"),
    ("Excuse me, where is the bus?", "Affedersiniz, otobüs nerede?", "excuse me"),
    ("Thank you, goodbye.", "Teşekkür ederim, hoşçakal.", "goodbye"),
    ("See you later.", "Sonra görüşürüz.", "later"),
    ("Good afternoon, my friend.", "Tünaydın arkadaşım.", "afternoon"),
    ("I want some cheese and bread.", "Biraz peynir ve ekmek istiyorum.", "cheese"),
    # =========================================================================
    # ERKEN KILIT ACICI HEDEFLI CUMLELER (1-er 1-er aninda acilis)
    # =========================================================================
    ("Take water.", "Su al.", "take"),
    ("Take food.", "Yiyecek al.", "take"),
    ("Go to this house.", "Bu eve git.", "house"),
    ("Write here.", "Buraya yaz.", "write"),
    ("Do not write here.", "Buraya yazma.", "write"),
    ("Give me my pen.", "Bana tükenmez kalemimi ver.", "pen"),
    ("Take my pen.", "Tükenmez kalemimi al.", "pen"),
    ("Give me my pencil.", "Bana kurşun kalemimi ver.", "pencil"),
    ("Take my pencil.", "Kurşun kalemimi al.", "pencil"),
    ("Open this.", "Bunu aç.", "open"),
    ("Read this.", "Bunu oku.", "read"),
    ("Write my name, please.", "Lütfen adımı yaz.", "name"),
    ("Read my name.", "Adımı oku.", "name"),
    ("I like this man.", "Bu adamı seviyorum.", "man"),
    ("Give this man water.", "Bu adama su ver.", "man"),
    ("I like this woman.", "Bu kadını seviyorum.", "woman"),
    ("Give this woman water.", "Bu kadına su ver.", "woman"),
    ("Who, me?", "Kim, ben mi?", "who"),
    ("I like this boy.", "Bu erkek çocuğu seviyorum.", "boy"),
    ("Give this boy a book.", "Bu erkek çocuğa bir kitap ver.", "boy"),
    ("I like this girl.", "Bu kız çocuğu seviyorum.", "girl"),
    ("Give this girl a book.", "Bu kız çocuğa bir kitap ver.", "girl"),
    ("Put this here.", "Bunu buraya koy.", "put"),
    ("It is on my bed.", "Yatağımın üstünde.", "on"),
    ("I make food.", "Yiyecek hazırlıyorum.", "make"),
    ("Make tea, please.", "Lütfen çay yap.", "make"),
    ("I make dinner.", "Akşam yemeği hazırlıyorum.", "dinner"),
    ("Eat dinner, please.", "Lütfen akşam yemeği ye.", "dinner"),
    ("I want to learn.", "Öğrenmek istiyorum.", "learn"),
    ("We learn at school.", "Okulda öğreniyoruz.", "learn"),
    ("Can I get water?", "Su alabilir miyim?", "get"),
    ("I get bread at the market.", "Marketten ekmek alıyorum.", "get"),
    ("Do not hurt me.", "Bana zarar verme.", "hurt"),
    ("Do not hurt the boy.", "Erkek çocuğa zarar verme.", "hurt"),
    ("I have pain.", "Ağrım var.", "pain"),
    ("I feel pain.", "Ağrı hissediyorum.", "pain"),
    ("I am well.", "İyiyim.", "well"),
    ("I feel well.", "İyi hissediyorum.", "well"),
    ("Are you well?", "İyi misin?", "well"),
    ("You are slow.", "Yavaşsın.", "slow"),
    ("He is slow.", "O yavaş.", "slow"),
    ("I am not slow.", "Yavaş değilim.", "slow"),
    ("This work is hard.", "Bu iş zor.", "hard"),
    ("This book is hard.", "Bu kitap zor.", "hard"),
    ("I am free now.", "Şimdi müsaitim.", "free"),
    ("Are you free now?", "Şimdi müsait misin?", "free"),
    ("This water is free.", "Bu su ücretsiz.", "free"),
    ("You are wrong.", "Yanılıyorsun.", "wrong"),
    ("I am wrong.", "Yanılıyorum.", "wrong"),
    ("This is wrong.", "Bu yanlış.", "wrong"),
    ("Try this, please.", "Lütfen bunu dene.", "try"),
    ("I want to try.", "Denemek istiyorum.", "try"),
    ("Try to sleep.", "Uyumaya çalış.", "try"),
]


def _extract_tokens_strict(english: str, vocab: set[str]) -> tuple[list[str], list[str]]:
    """
    practice_service.extract_required_words ile ayni token cozumlemesini yapar;
    ek olarak eslesmeyen (OOV) tokenlari ve yasakli tekil kelimeleri dondurur.
    """
    normalized = english.replace("’", "'").strip().lower()
    matched: list[str] = []
    seen: set[str] = set()

    def _add(tok: str) -> None:
        if tok not in seen:
            seen.add(tok)
            matched.append(tok)

    for inflected, base_phrase in PHRASE_INFLECTIONS.items():
        if base_phrase in vocab:
            pattern = re.compile(rf"(?<![a-z']){re.escape(inflected)}(?![a-z'])")
            if pattern.search(normalized):
                _add(base_phrase)
                normalized = pattern.sub(" ", normalized)

    multi_phrases = sorted([w for w in vocab if " " in w], key=len, reverse=True)
    for phrase in multi_phrases:
        pattern = re.compile(rf"(?<![a-z']){re.escape(phrase)}(?![a-z'])")
        if pattern.search(normalized):
            _add(phrase)
            normalized = pattern.sub(" ", normalized)

    tokens = re.findall(r"[a-z]+(?:'[a-z]+)?", normalized)
    unknown: list[str] = []
    forbidden: list[str] = []

    for tok in tokens:
        if tok in FORBIDDEN_PRE_A1_TOKENS:
            forbidden.append(tok)

        if tok in vocab:
            _add(tok)
            continue

        mapped = IRREGULAR_INFLECTIONS.get(tok)
        if mapped and mapped in vocab:
            _add(mapped)
            continue

        candidates: list[str] = []
        if tok.endswith("ies") and len(tok) > 4:
            candidates.append(tok[:-3] + "y")
        if tok.endswith("es") and len(tok) > 3:
            candidates.append(tok[:-2])
            candidates.append(tok[:-1])
        if tok.endswith("s") and len(tok) > 2:
            candidates.append(tok[:-1])

        matched_cand = False
        for cand in candidates:
            if cand in vocab:
                _add(cand)
                matched_cand = True
                break
        if not matched_cand:
            unknown.append(tok)

    return matched, sorted(set(unknown + [f"FORBIDDEN:{f}" for f in forbidden]))


_A_VOWEL_RE = re.compile(r"\b[aA]\s+[aeiouAEIOU]")
_AN_CONS_RE = re.compile(r"\b[aA]n\s+[^aeiouAEIOU\s]")
_UNCOUNTABLE_ART_RE = re.compile(
    r"\b(?:a|an)\s+(?:water|food|bread|tea|coffee|milk|sugar|salt|money|medicine|soap|meat|rice|soup|fruit|juice|paper|pain|time)\b",
    re.IGNORECASE,
)
_TO_HOME_RE = re.compile(r"\b(?:go|come|stay)\s+to\s+home\b", re.IGNORECASE)
_TR_EN_LEAK_RE = re.compile(r"\b(?:the|my|your|with|and|from|this|that)\b", re.IGNORECASE)
_TR_BROKEN_MORPH_RE = re.compile(
    r"\b(?:kitapı|ekmeki|yatakı|bıçakı|kaşıkı|tabakı|bardakı)\b|çorba(?:yı)?\s+ye\b",
    re.IGNORECASE,
)
_TR_BAD_CAP_RE = re.compile(r"^I(?:ki\b|yi|la[çc]|htiya|ste|ç)")


def _check_surface_quality(idx: int, en_s: str, tr_s: str) -> None:
    """Ingilizce ve Turkce yuzey gramer, noktalama ve uyum kurallarini denetler."""
    if not en_s[0].isupper() or en_s[-1] not in ".?!":
        raise ValueError(f"Satir {idx}: Ingilizce buyuk harf/noktalama hatasi -> {en_s}")
    if "  " in en_s:
        raise ValueError(f"Satir {idx}: Ingilizce cift bosluk hatasi -> {en_s}")
    if "'" in en_s or "’" in en_s:
        raise ValueError(f"Satir {idx}: Kisaltma / kesme isareti yasak -> {en_s}")
    if _A_VOWEL_RE.search(en_s) or _AN_CONS_RE.search(en_s):
        raise ValueError(f"Satir {idx}: a/an fonetik uyum hatasi -> {en_s}")
    if _UNCOUNTABLE_ART_RE.search(en_s):
        raise ValueError(f"Satir {idx}: Sayilamaz isim ile a/an yasak -> {en_s}")
    if _TO_HOME_RE.search(en_s):
        raise ValueError(f"Satir {idx}: 'to home' kalibi yasak -> {en_s}")

    if not tr_s[0].isupper() or tr_s[-1] not in ".?!":
        raise ValueError(f"Satir {idx}: Turkce buyuk harf/noktalama hatasi -> {tr_s}")
    if "  " in tr_s:
        raise ValueError(f"Satir {idx}: Turkce cift bosluk hatasi -> {tr_s}")
    if _TR_EN_LEAK_RE.search(tr_s):
        raise ValueError(f"Satir {idx}: Turkce icinde Ingilizce sizinti -> {tr_s}")
    if _TR_BROKEN_MORPH_RE.search(tr_s):
        raise ValueError(f"Satir {idx}: Turkce bozuk ek/fiil eslesmesi -> {tr_s}")
    if _TR_BAD_CAP_RE.search(tr_s):
        raise ValueError(f"Satir {idx}: Turkce buyuk 'İ' harfi hatasi -> {tr_s}")
    if en_s.endswith("?") != tr_s.endswith("?"):
        raise ValueError(f"Satir {idx}: Soru isareti senkron hatasi -> EN='{en_s}' | TR='{tr_s}'")


def validate_deps_pre_a1_pool(
    pool: Sequence[tuple[str, str, str]],
    pre_a1_words: Sequence[str],
    min_sentences: int = 300,
) -> dict[str, object]:
    """
    DEPS Pre-A1 cumle havuzunu tum pedagojik ve teknik kurallara gore dogrular.
    Tek bir hata bile varsa ValueError firlatir.
    """
    ordered_words = [w.strip() for w in pre_a1_words if w and w.strip()]
    vocab = {w.lower() for w in ordered_words}

    if len(pool) < min_sentences:
        raise ValueError(f"Cumle sayisi yetersiz: {len(pool)} (en az {min_sentences} olmali)")

    seen_sentences: set[str] = set()
    used_words: set[str] = set()
    sentence_reqs: list[list[str]] = []

    for idx, (en, tr, kw) in enumerate(pool, start=1):
        en_s = en.strip()
        tr_s = tr.strip()
        kw_s = kw.strip().lower()

        if not en_s or not tr_s:
            raise ValueError(f"Satir {idx}: Bos Ingilizce veya Turkce cumle")

        _check_surface_quality(idx, en_s, tr_s)

        low = en_s.lower()
        if low in seen_sentences:
            raise ValueError(f"Satir {idx}: Tekrarlayan cumle -> {en_s}")
        seen_sentences.add(low)

        req, bad_tokens = _extract_tokens_strict(en_s, vocab)
        if bad_tokens:
            raise ValueError(f"Satir {idx}: Gecersiz/yasakli token {bad_tokens} -> {en_s}")
        if not req:
            raise ValueError(f"Satir {idx}: Hic kelime eslesmedi -> {en_s}")

        if not kw_s or kw_s not in vocab:
            raise ValueError(f"Satir {idx}: Gecersiz key_word='{kw}' -> {en_s}")

        used_words.update(req)
        sentence_reqs.append(req)

    covered_count = len(used_words)
    if covered_count < 295:
        missing = sorted(vocab - used_words)
        raise ValueError(
            f"Pre-A1 kelime kapsami yetersiz: {covered_count}/{len(vocab)} (en az 295). Eksikler: {missing[:20]}"
        )

    unlock_counts: dict[int, int] = {}
    for n, min_required in UNLOCK_THRESHOLDS.items():
        known = {w.lower() for w in ordered_words[:n]}
        cnt = sum(1 for req in sentence_reqs if all(tok in known for tok in req))
        unlock_counts[n] = cnt
        if cnt < min_required:
            raise ValueError(
                f"Ilk {n} kelimede acilan cumle sayisi yetersiz: {cnt} < {min_required}"
            )

    full_cnt = sum(1 for req in sentence_reqs if all(tok in vocab for tok in req))
    if full_cnt != len(pool):
        raise ValueError(f"Tum kelimelerle acilan cumle sayisi eslesmiyor: {full_cnt} != {len(pool)}")
    unlock_counts[len(ordered_words)] = full_cnt

    return {
        "total_sentences": len(pool),
        "covered_words": covered_count,
        "total_words": len(vocab),
        "missing_words": sorted(vocab - used_words),
        "unlock_counts": unlock_counts,
    }
