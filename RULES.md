# Spilleregler (udkast v0.1)

Et forenklet Hearthstone-inspireret kortspil med OSRS-tema. Engelske termer i parentes er de navne,
vi bruger i koden.

## Overblik

To spillere skiftes til at spille kort. Hver spiller har en **helt** (hero) med
**Hitpoints**. Du vinder, når modstanderens helt kommer ned på 0 Hitpoints eller derunder.

## Ressourcer

| Begreb | Kode | Betydning |
|---|---|---|
| Hitpoints | `hitpoints` | Heltens liv. Starter på **20**. |
| Prayer points | `prayer` | Det, kort koster at spille (svarer til "mana"). |
| Maks. prayer | `max_prayer` | Starter på 0. Stiger med 1 i starten af hver af dine ture, op til **10**. |

## Opsætning

1. Hver spiller har et dæk på **20 kort**. I v1 bruger begge spillere det samme faste dæk.
2. Dækket blandes.
3. Spilleren, der starter, trækker **3 kort**. Den anden spiller trækker **4 kort**
   (kompensation for at starte som nummer to).

## En tur

1. **Start af tur**
   - `max_prayer` stiger med 1 (højst 10), og dine prayer points fyldes op til `max_prayer`.
   - Du trækker 1 kort. Er dit dæk tomt, mister din helt i stedet **2 Hitpoints** (fatigue).
   - Er din hånd fuld (**7 kort**), bliver det trukne kort smidt væk.
   - Dine minions kan angribe igen.
2. **Hovedfase**: i vilkårlig rækkefølge og så mange gange du vil (og har råd til):
   - Spil et kort fra hånden ved at betale dets pris i prayer points.
   - Angrib med en af dine minions (se Kamp).
3. **Slut tur**: turen går videre til modstanderen. Ubrugte prayer points går tabt.

## Korttyper

### Minion
Et væsen, der lægges på din side af brættet.
- Har **Attack** (`attack`) og **Hitpoints** (`health`).
- Du kan højst have **5 minions** på brættet.
- En minion kan **ikke angribe i den tur, den blev spillet** (summoning sickness).

### Spell
Har en effekt med det samme og smides derefter væk.

## Kamp

- Hver minion kan angribe **én gang per tur**.
- Et angreb rammer enten en fjendtlig minion eller den fjendtlige helt.
- **Minion mod minion:** begge giver deres Attack som skade til den anden *samtidig*.
- **Minion mod helt:** helten mister Hitpoints svarende til minionens Attack. Helten slår ikke igen.
- En minion, der har 0 Hitpoints eller derunder, dør og fjernes fra brættet.
- Skade bliver liggende. Minions heler ikke af sig selv mellem ture.
- Helte kan ikke selv angribe i v1.

## Special powers

En minion kan have én eller flere **special powers** (`special_powers`): unikke egenskaber,
der står i kortets tekst. Hver special power har en **udløser** (trigger), der bestemmer, hvornår den
virker:

| Udløser | Kode | Hvornår | Svarer til (Hearthstone) |
|---|---|---|---|
| **On play** | `ON_PLAY` | Én gang, når kortet spilles fra hånden. | Battlecry |
| **On death** | `ON_DEATH` | Én gang, når minionen dør. | Deathrattle |
| **Passive** | `PASSIVE` | Hele tiden, så længe minionen er på brættet. | fx Taunt |

Eksempler:
- *On play: Giv 1 skade til en fjendtlig minion.*
- *On death: Giv 2 skade til den fjendtlige helt.*
- *Passive: **Guard**.* Har modstanderen en minion med Guard, skal dine angreb ramme en Guard-minion.

## Sejr

Når en helt kommer ned på 0 Hitpoints eller derunder, slutter spillet med det samme, og den anden
spiller vinder.

## Eksempelkort

| Navn | Type | Pris | Attack | HP | Tekst |
|---|---|---|---|---|---|
| Goblin | Minion | 1 | 1 | 2 | *"Lumbridges mest berømte indbygger."* |
| Al Kharid Warrior | Minion | 2 | 3 | 2 | — |
| Barbarian | Minion | 3 | 3 | 2 | *On death:* Giv 2 skade til den fjendtlige helt. |
| Hill Giant | Minion | 4 | 3 | 5 | *Passive:* **Guard** |
| Wind Strike | Spell | 1 | — | — | Giv 2 skade til en vilkårlig minion eller helt. |
| Shark | Spell | 2 | — | — | Din helt får 5 Hitpoints tilbage (højst op til 20). |

## Senere versioner (ikke i v1)

Besluttet, men gemt til senere, så v1 forbliver simpel:

- **Hero power:** hver helt får en evne, der koster **2 prayer** og kan bruges én gang per tur.
- **Egne dæk:** spillerne kan bygge deres eget dæk (fx "Melee", "Magic", "Ranged").
- **Våben:** helte kan måske udstyres med våben og selv angribe.
- **Combat-triangel:** melee > ranged > magic > melee som mekanik.
- Tempoet (20 Hitpoints, 20 kort) tages op igen, når vi har spillet nogle runder.
