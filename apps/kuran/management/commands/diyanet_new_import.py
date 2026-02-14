import requests
from bs4 import BeautifulSoup
import sqlite3
import re

def get_page_content(url):
    """Sayfa içeriğini getir"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"Sayfa getirilemedi {url}: {e}")
        return None

def extract_verse_data(html_content):
    """HTML'den ayet numaralarını ve Arapça metinleri çıkar"""
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Ayet verilerini saklamak için liste
    verses_data = []
    
    # Ayet numarası ve metinlerini bul
    ayet_containers = soup.find_all('div', class_='startPageAyetsHolder')
    
    for container in ayet_containers:
        # Ayet numaralarını bul
        ayet_numbers = container.find_all('div', class_='ayetNumAr')
        # Arapça metinleri bul
        ayet_texts = container.find_all('div', class_='ar spAyetText')
        
        # Her ayet için numara ve metni eşleştir
        for i, (num_div, text_div) in enumerate(zip(ayet_numbers, ayet_texts)):
            ayet_no = num_div.text.strip()
            arabic_text = text_div.text.strip()
            
            # HTML entity'leri temizle (&#160; gibi)
            arabic_text = arabic_text.replace('&#160;', ' ')
            arabic_text = arabic_text.replace('\u00a0', ' ')  # Non-breaking space
            
            verses_data.append({
                'ayet_no': ayet_no,
                'arabic_text': arabic_text
            })
    
    return verses_data

def extract_page_info(html_content):
    """Sayfadan sure adı, sayfa no ve cüz bilgisini çıkar"""
    soup = BeautifulSoup(html_content, 'html.parser')
    
    page_info = {}
    
    # Sure adı
    sure_name_div = soup.find('span', class_='arSureName')
    if sure_name_div:
        page_info['sure_name'] = sure_name_div.text.strip()
    else:
        # Alternatif: URL'den sure adını çıkar
        page_info['sure_name'] = ""
    
    # Sayfa numarası
    page_number_div = soup.find('span', class_='arPageNumber')
    if page_number_div:
        page_info['page_number'] = page_number_div.text.strip()
    else:
        page_info['page_number'] = "1"
    
    # Cüz bilgisi
    cuz_div = soup.find('span', class_='arCuzName')
    if cuz_div:
        cuz_text = cuz_div.text.strip()
        # Cüz numarasını çıkar (Arapça rakam)
        cuz_number = ''.join(filter(str.isdigit, cuz_text))
        page_info['cuz_number'] = cuz_number
    else:
        page_info['cuz_number'] = "1"
    
    return page_info

def get_sure_id_from_db(sure_name_arabic, cursor):
    """Arapça sure adından sure_id'yi bul"""
    # Arapça sure adlarını normalize et
    sure_name_mapping = {
        'سُورَةُ  الْبَقَرَةِ': 'البقرة',
        'سُورَةُ  فَاتِحَةِ': 'الفاتحة',
        'سورة البقرة': 'البقرة',
        'سورة الفاتحة': 'الفاتحة',
        # Diğer sureleri ekleyebilirsiniz
    }
    
    cleaned_name = sure_name_arabic.strip()
    
    # Mapping'te varsa
    if cleaned_name in sure_name_mapping:
        sure_name_to_search = sure_name_mapping[cleaned_name]
    else:
        # "سُورَةُ  " önekini temizle
        sure_name_to_search = cleaned_name.replace('سُورَةُ', '').strip()
    
    # Veritabanında sure adını ara
    query = "SELECT id FROM sureler WHERE arapca_ad LIKE ?"
    cursor.execute(query, (f'%{sure_name_to_search}%',))
    result = cursor.fetchone()
    
    if result:
        return result[0]
    
    # Eğer bulamazsak URL'den sure numarasını çıkarmaya çalış
    return None

def extract_sure_number_from_url(url):
    """URL'den sure numarasını çıkar"""
    # Örnek: .../bakara-suresi-2/... pattern'ini ara
    pattern = r'/([a-z]+)-suresi-(\d+)'
    match = re.search(pattern, url)
    if match:
        return int(match.group(2))
    return None

def update_database(verses_data, page_info, url, db_path):
    """SQLite veritabanını güncelle"""
    try:
        # SQLite bağlantısı
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Sure ID'yi bul
        sure_id = get_sure_id_from_db(page_info['sure_name'], cursor)
        
        # Eğer sure adından bulamadıysak URL'den dene
        if not sure_id:
            sure_id = extract_sure_number_from_url(url)
        
        if not sure_id:
            print(f"Sure ID bulunamadı: {page_info['sure_name']}")
            # Tüm ayetleri listele
            print("Mevcut sureler:")
            cursor.execute("SELECT id, arapca_ad FROM sureler")
            for row in cursor.fetchall():
                print(f"  ID: {row[0]}, Ad: {row[1]}")
            return False
        
        # Her ayet için veritabanını güncelle
        update_count = 0
        for verse in verses_data:
            # Arapça ayet numarasını normal rakama çevir
            ayet_no_arabic = verse['ayet_no']
            ayet_no_normal = convert_arabic_number(ayet_no_arabic)
            
            # Update sorgusu - SQLite için
            update_query = """
            UPDATE ayetler 
            SET arapca_metin = ?, 
                sayfa = ?, 
                cuz = ?
            WHERE sure_id = ? 
                AND ayet_no = ?
            """
            
            values = (
                verse['arabic_text'],
                convert_arabic_number(page_info['page_number']),
                convert_arabic_number(page_info['cuz_number']),
                sure_id,
                ayet_no_normal
            )
            
            cursor.execute(update_query, values)
            
            # Etkilenen satır sayısını kontrol et
            if cursor.rowcount > 0:
                update_count += 1
                print(f"✓ Güncellendi: Sure {sure_id}, Ayet {ayet_no_normal}")
            else:
                # Ayet mevcut değilse INSERT yap
                print(f"! Ayet bulunamadı: Sure {sure_id}, Ayet {ayet_no_normal} - INSERT yapılabilir")
        
        # Değişiklikleri kaydet
        conn.commit()
        print(f"\nToplam {update_count}/{len(verses_data)} ayet güncellendi.")
        
        return True
        
    except sqlite3.Error as err:
        print(f"SQLite error: {err}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def convert_arabic_number(arabic_num):
    """Arapça rakamları normal rakamlara çevir"""
    arabic_to_normal = {
        '٠': '0', '۰': '0',
        '١': '1', '۱': '1',
        '٢': '2', '۲': '2',
        '٣': '3', '۳': '3',
        '٤': '4', '۴': '4',
        '٥': '5', '۵': '5',
        '٦': '6', '۶': '6',
        '٧': '7', '۷': '7',
        '٨': '8', '۸': '8',
        '٩': '9', '۹': '9'
    }
    
    # Eğer string değilse, direkt döndür
    if not isinstance(arabic_num, str):
        arabic_num = str(arabic_num)
    
    result = ''
    for char in arabic_num:
        if char in arabic_to_normal:
            result += arabic_to_normal[char]
        else:
            result += char
    
    # Rakamları temizle
    digits = ''.join(filter(str.isdigit, result))
    if digits:
        return int(digits)
    elif result.isdigit():
        return int(result)
    else:
        # Eğer rakam yoksa orijinal değeri döndür
        return arabic_num.strip()

def scrape_and_update(url, db_path):
    """Ana fonksiyon: Sayfayı çek, veriyi çıkar, DB'yi güncelle"""
    print(f"\n{'='*60}")
    print(f"İşleniyor: {url}")
    print(f"{'='*60}")
    
    # 1. Sayfa içeriğini al
    html_content = get_page_content(url)
    if not html_content:
        return False
    
    # 2. Ayet verilerini çıkar
    verses_data = extract_verse_data(html_content)
    if not verses_data:
        print("Ayet verisi bulunamadı!")
        return False
    
    # 3. Sayfa bilgilerini çıkar
    page_info = extract_page_info(html_content)
    
    print(f"\nBulundu: {len(verses_data)} ayet")
    print(f"Sayfa: {page_info.get('page_number')} → {convert_arabic_number(page_info.get('page_number'))}")
    print(f"Cüz: {page_info.get('cuz_number')} → {convert_arabic_number(page_info.get('cuz_number'))}")
    print(f"Sure: {page_info.get('sure_name')}")
    
    # İlk birkaç ayeti göster
    print("\nİlk 3 ayet örneği:")
    for i, verse in enumerate(verses_data[:3]):
        print(f"  Ayet {verse['ayet_no']}: {verse['arabic_text'][:50]}...")
    
    # 4. Veritabanını güncelle
    success = update_database(verses_data, page_info, url, db_path)
    
    return success

def get_sure_list(db_path):
    """Veritabanındaki sureleri listele"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, turkce_ad, arapca_ad FROM sureler ORDER BY id")
        sures = cursor.fetchall()
        
        print("\nVeritabanındaki Sureler:")
        print("-" * 60)
        for sure in sures:
            print(f"ID: {sure[0]:2} | Türkçe: {sure[1]:20} | Arapça: {sure[2]}")
        
        conn.close()
        return sures
    except sqlite3.Error as e:
        print(f"Veritabanı hatası: {e}")
        return []

def main():
    # SQLite veritabanı yolu
    db_path = "kuran.db"  # Veritabanınızın yolunu buraya girin
    
    # Veritabanındaki sureleri göster
    get_sure_list(db_path)
    
    # İşlenecek URL listesi
    urls = [
        'https://kuran.diyanet.gov.tr/mushaf_v2/kuran-1/fatiha-suresi-1/ayet-1/kuran-yolu-meali-5',
        'https://kuran.diyanet.gov.tr/mushaf_v2/kuran-1/bakara-suresi-2/ayet-1/kuran-yolu-meali-5',
        'https://kuran.diyanet.gov.tr/mushaf_v2/kuran-1/bakara-suresi-2/ayet-6/kuran-yolu-meali-5'
    ]
    
    # Her URL için işlemi yap
    for url in urls:
        success = scrape_and_update(url, db_path)
        if success:
            print(f"\n✓ {url} başarıyla işlendi")
        else:
            print(f"\n✗ {url} işlenemedi")
        print("-" * 60)

if __name__ == "__main__":
    main()