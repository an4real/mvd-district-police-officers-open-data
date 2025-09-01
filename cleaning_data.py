import pandas as pd
import os
import glob
import json
from bs4 import BeautifulSoup

folder_path = r"PATH_WITH_YOUR_FILES"

file_pattern = os.path.join(folder_path, "region_*_data.json")
file_list = glob.glob(file_pattern)

def load_json(file_path):
    """Функция для загрузки JSON файла и конвертации в DataFrame"""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
        
        return pd.DataFrame(data)
    except Exception as e:
        print(f"Ошибка при загрузке файла {file_path}: {e}")
        return pd.DataFrame() 

data_frames = [load_json(file) for file in file_list]

policemen = pd.concat(data_frames, ignore_index=True)

def parse_html_to_dataframe(html_data):

    if not isinstance(html_data, str):
        return {}

    soup = BeautifulSoup(html_data, 'html.parser')

    name = soup.find('b').text.strip() if soup.find('b') else ''
    position = soup.find('div', class_='sl-item-subtitle').text.strip() if soup.find('div', class_='sl-item-subtitle') else ''
    
  
    phones = ''
    phone_tag = soup.find('div', class_='sl-list font14')
    if phone_tag:
        phone_b = phone_tag.find('b')
        if phone_b:
            phones = phone_b.text.strip()


    address = ''
    address_tag = soup.find('div', class_='sl-list font14')
    if address_tag:
        address_b = address_tag.find('b')
        if address_b:
            address = address_b.text.strip()


    addresses = []
    addresses_section = soup.find('ul', class_='sl-list-column no-style')
    if addresses_section:
        for li in addresses_section.find_all('li', class_='ico i_hm map-child'):
            address_text = li.text.strip()
            if address_text and not address_text.startswith('8'):  
                addresses.append(address_text)

    formatted_addresses = '; '.join(addresses)

    working_hours = soup.find('div', class_='sl-list font14').find('p').text.strip() if soup.find('div', class_='sl-list font14') and soup.find('div', class_='sl-list font14').find('p') else ''


    return {
        'Name': name,
        'Position': position,
        'Phone': phones,
        'Primary Address': address, 
        'All Addresses': formatted_addresses, 
        'Working Hours': working_hours
    }

parsed_data = []
for html_content in policemen.iloc[:, 0]: 
    parsed_data.append(parse_html_to_dataframe(html_content))

df = pd.DataFrame(parsed_data)

print(df)