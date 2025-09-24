"""
main.py: Třetí projekt do Engeto Online Python Akademie
author: Daniel Jordán
email: danieljordan445@gmail.com
discord: danieljordan445
"""

import sys
import requests
from bs4 import BeautifulSoup
import csv


def stahni_html(url):
    """Stáhne a vrátí HTML kód stránky."""
    try:
        odpoved = requests.get(url)
        odpoved.raise_for_status()
        odpoved.encoding = "utf-8"
        return BeautifulSoup(odpoved.text, "html.parser")
    except requests.RequestException as e:
        print(f"CHYBA při stahování stránky: {e}")
        sys.exit(1)


def najdi_obce(soup):
    """Najde všechny obce a jejich odkazy na detail."""
    obce = []
    radky = soup.find_all("tr")

    for radek in radky:
        bunky = radek.find_all("td")
        if len(bunky) >= 3:
            odkaz = bunky[0].find("a")
            if odkaz and odkaz.text.strip().isdigit():
                kod = odkaz.text.strip()
                nazev = bunky[1].get_text(strip=True)
                relativni = odkaz.get("href")
                kompletni = "https://www.volby.cz/pls/ps2017nss/" + relativni
                obce.append((kod, nazev, kompletni))

    if not obce:
        print("CHYBA: Nebyly nalezeny žádné obce!")
        sys.exit(1)

    return obce


def zpracuj_obec(url_obce):
    """Vrátí výsledky jedné obce (voliči, obálky, platné hlasy, strany)."""
    soup = stahni_html(url_obce)

    volici, obalky, platne_hlasy = 0, 0, 0
    vysledky_stran = {}

    # tabulky s účastí
    for tabulka in soup.find_all("table"):
        for radek in tabulka.find_all("tr"):
            bunky = radek.find_all("td")
            if len(bunky) >= 8:
                text3 = bunky[3].text.strip().replace(" ", "")
                text4 = bunky[4].text.strip().replace(" ", "")
                text7 = bunky[7].text.strip().replace(" ", "")
                if text3.isdigit() and text4.isdigit() and text7.isdigit():
                    volici = int(text3)
                    obalky = int(text4)
                    platne_hlasy = int(text7)
                    break
        if volici > 0:
            break

    # tabulky se stranami
    for tabulka in soup.find_all("table"):
        hlavicka = tabulka.find("tr")
        if hlavicka and ("Strana" in hlavicka.text or "Hlasy" in hlavicka.text):
            for radek in tabulka.find_all("tr")[1:]:
                bunky = radek.find_all("td")
                if len(bunky) >= 3:
                    nazev_strany = bunky[1].get_text(strip=True)
                    hlasy = bunky[2].text.strip().replace(" ", "")
                    if hlasy.isdigit():
                        vysledky_stran[nazev_strany] = int(hlasy)

    return volici, obalky, platne_hlasy, vysledky_stran


def uloz_csv(data, vsechny_strany, soubor):
    """Uloží výsledky do CSV souboru."""
    hlavicka = ["kod", "obec", "volici", "obalky", "platne_hlasy"] + vsechny_strany
    try:
        with open(soubor, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(hlavicka)
            for kod, nazev, volici, obalky, platne, strany in data:
                radek = [kod, nazev, volici, obalky, platne]
                for s in vsechny_strany:
                    radek.append(strany.get(s, 0))
                writer.writerow(radek)
        print(f"Soubor uložen: {soubor}")
    except Exception as e:
        print(f"CHYBA při ukládání souboru: {e}")
        sys.exit(1)


def main():
    if len(sys.argv) != 3:
        print("Použití: py main.py <URL> <vystup.csv>")
        sys.exit(1)

    url, vystup = sys.argv[1], sys.argv[2]

    if "volby.cz" not in url or "ps32" not in url:
        print("CHYBA: Musí jít o odkaz na volby.cz s ps32")
        sys.exit(1)

    if not vystup.endswith(".csv"):
        print("CHYBA: Výstup musí být CSV")
        sys.exit(1)

    soup = stahni_html(url)
    obce = najdi_obce(soup)

    data = []
    vsechny_strany = set()

    for i, (kod, nazev, odkaz) in enumerate(obce, 1):
        print(f"Zpracovávám {i}/{len(obce)}: {nazev}")
        volici, obalky, platne, strany = zpracuj_obec(odkaz)
        data.append((kod, nazev, volici, obalky, platne, strany))
        vsechny_strany.update(strany.keys())

    uloz_csv(data, sorted(vsechny_strany), vystup)
    print("Hotovo!")


if __name__ == "__main__":
    main()
