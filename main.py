"""
main.py: třetí projekt do Engeto Online Python Akademie
author: Daniel Jordán
email: danieljordan445@gmail.com
"""

import sys
import requests
from bs4 import BeautifulSoup
import csv

def main():
    """Hlavní funkce programu."""
    print("Elections Scraper - Volby 2017")
    print("=" * 40)
    
    # Kontrola argumentů
    if len(sys.argv) != 3:
        print("CHYBA: Musíte zadat přesně 2 argumenty!")
        print("Použití: py main.py <URL> <nazev_souboru.csv>")
        sys.exit(1)
    
    url = sys.argv[1]
    nazev_souboru = sys.argv[2]
    
    # Kontrola správnosti URL
    if "volby.cz" not in url or "ps32" not in url:
        print("CHYBA: Nesprávný odkaz! Odkaz musí být z volby.cz a obsahovat ps32")
        sys.exit(1)
    
    # Kontrola přípony souboru
    if not nazev_souboru.endswith('.csv'):
        print("CHYBA: Výstupní soubor musí mít příponu .csv")
        sys.exit(1)
    
    print(f"Stahuji data z: {url}")
    print("Čekejte prosím...")
    
    # Stáhneme hlavní stránku
    try:
        odpoved = requests.get(url)
        odpoved.raise_for_status()
        odpoved.encoding = 'utf-8'
        soup = BeautifulSoup(odpoved.text, 'html.parser')
    except requests.RequestException as e:
        print(f"CHYBA při stahování stránky: {e}")
        sys.exit(1)
    
    # Najdeme všechny obce
    print("Hledám obce...")
    obce = []
    
    # Projdeme všechny řádky tabulky
    radky = soup.find_all('tr')
    for radek in radky:
        bunky = radek.find_all('td')
        
        # Potřebujeme alespoň 3 buňky
        if len(bunky) >= 3:
            prvni_bunka = bunky[0]
            odkaz_element = prvni_bunka.find('a')
            
            # Kontrola, zda je v první buňce číslo obce
            if odkaz_element and odkaz_element.text.strip().isdigit():
                kod_obce = odkaz_element.text.strip()
                nazev_obce = bunky[1].get_text(strip=True)
                
                # Vytvoříme kompletní URL
                relativni_odkaz = odkaz_element.get('href')
                if relativni_odkaz:
                    kompletni_odkaz = "https://www.volby.cz/pls/ps2017nss/" + relativni_odkaz
                    obce.append([kod_obce, nazev_obce, kompletni_odkaz])
    
    if not obce:
        print("CHYBA: Nebyly nalezeny žádné obce!")
        sys.exit(1)
    
    print(f"Nalezeno {len(obce)} obcí")
    print("=" * 40)
    
    # Zpracujeme každou obec
    data = []
    
    for i in range(len(obce)):
        kod = obce[i][0]
        nazev = obce[i][1]
        url_obce = obce[i][2]
        
        print(f"Zpracovávám {i+1:3d}/{len(obce)}: {nazev}")
        
        try:
            # Stáhneme stránku obce
            odpoved_obce = requests.get(url_obce)
            odpoved_obce.raise_for_status()
            odpoved_obce.encoding = 'utf-8'
            soup_obce = BeautifulSoup(odpoved_obce.text, 'html.parser')
            
            # Inicializace
            volici = 0
            obalky = 0
            platne_hlasy = 0
            vysledky_stran = {}
            
            # Najdeme tabulky
            tabulky = soup_obce.find_all('table')
            
            # Hledáme údaje o účasti
            for tabulka in tabulky:
                radky_tabulky = tabulka.find_all('tr')
                for radek in radky_tabulky:
                    bunky = radek.find_all('td')
                    if len(bunky) >= 8:
                        try:
                            # Kontrola, zda jsou v buňkách čísla
                            text3 = bunky[3].text.strip().replace(' ', '')
                            text4 = bunky[4].text.strip().replace(' ', '')
                            text7 = bunky[7].text.strip().replace(' ', '')
                            
                            if text3.isdigit() and text4.isdigit() and text7.isdigit():
                                volici = int(text3)
                                obalky = int(text4)
                                platne_hlasy = int(text7)
                                break
                        except:
                            continue
                
                if volici > 0:
                    break
            
            # Hledáme výsledky stran
            for tabulka in tabulky:
                hlavicka = tabulka.find('tr')
                if hlavicka:
                    hlavicka_text = hlavicka.text.lower()
                    if 'strana' in hlavicka_text or 'hlasy' in hlavicka_text:
                        radky_stran = tabulka.find_all('tr')
                        
                        # Přeskočíme hlavičku
                        for j in range(1, len(radky_stran)):
                            bunky = radky_stran[j].find_all('td')
                            if len(bunky) >= 3:
                                try:
                                    nazev_strany = bunky[1].get_text(strip=True)
                                    pocet_hlasu_text = bunky[2].text.strip().replace(' ', '')
                                    
                                    if pocet_hlasu_text.isdigit() and len(nazev_strany) > 1:
                                        vysledky_stran[nazev_strany] = int(pocet_hlasu_text)
                                except:
                                    continue
            
            # Přidáme data, pokud jsme něco našli
            if volici > 0 or obalky > 0:
                radek_dat = [kod, nazev, volici, obalky, platne_hlasy, vysledky_stran]
                data.append(radek_dat)
            else:
                print(f"    VAROVÁNÍ: Pro obec {nazev} nebyla nalezena data")
                
        except Exception as e:
            print(f"    CHYBA při zpracování obce {nazev}: {e}")
            continue
    
    print("=" * 40)
    print(f"Úspěšně zpracováno: {len(data)} obcí")
    
    # Uložíme data do CSV
    if len(data) > 0:
        print("Ukládám data do CSV souboru...")
        
        # Najdeme všechny strany
        vsechny_strany = []
        for radek in data:
            vysledky_stran = radek[5]  # výsledky stran jsou na pozici 5
            for strana in vysledky_stran:
                if strana not in vsechny_strany:
                    vsechny_strany.append(strana)
        
        # Seřadíme strany
        vsechny_strany.sort()
        
        # Vytvoříme hlavičku
        hlavicka = ['kod', 'obec', 'volici', 'obalky', 'platne_hlasy']
        for strana in vsechny_strany:
            hlavicka.append(strana)
        
        try:
            # Otevřeme soubor pro zápis
            with open(nazev_souboru, 'w', newline='', encoding='utf-8-sig') as soubor:
                writer = csv.writer(soubor, delimiter=';')
                
                # Zapíšeme hlavičku
                writer.writerow(hlavicka)
                
                # Zapíšeme data
                for radek in data:
                    kod = radek[0]
                    nazev = radek[1]
                    volici = radek[2]
                    obalky = radek[3]
                    platne_hlasy = radek[4]
                    vysledky_stran = radek[5]
                    
                    # Vytvoříme řádek pro CSV
                    csv_radek = [kod, nazev, volici, obalky, platne_hlasy]
                    
                    # Přidáme výsledky pro každou stranu
                    for strana in vsechny_strany:
                        if strana in vysledky_stran:
                            csv_radek.append(vysledky_stran[strana])
                        else:
                            csv_radek.append(0)
                    
                    writer.writerow(csv_radek)
            
            print(f"Úspěšně uloženo do souboru: {nazev_souboru}")
            print("HOTOVO!")
            
        except Exception as e:
            print(f"CHYBA při ukládání souboru: {e}")
            sys.exit(1)
    else:
        print("CHYBA: Nebyla získána žádná data k uložení!")
        sys.exit(1)

if __name__ == "__main__":
    main()