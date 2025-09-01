# data_processing.py

import requests
from bs4 import BeautifulSoup
import json
import time

def get_data(url, retries=3):
    """Запрос данных по указанному URL."""
    for attempt in range(retries):
        try:
            response = requests.get(url, verify=True, timeout=30)
            response.raise_for_status()
            if 'application/json' in response.headers.get('Content-Type', ''):
                return response.json()
            elif 'text/html' in response.headers.get('Content-Type', ''):
                soup = BeautifulSoup(response.text, 'html.parser')
                options = soup.find_all('option')
                return [{'value': option.get('value'), 'label': option.text.strip()} for option in options]
            else:
                print(f"Неизвестный формат ответа: {response.headers.get('Content-Type')}")
                return None
        except requests.exceptions.RequestException:
            if attempt + 1 == retries:
                print("Превышено количество попыток.")
                return None
            time.sleep(2)

def get_districts(search_url, retries=3):
    """Получение данных по районам и проверка наличия следующих страниц."""
    for attempt in range(retries):
        try:
            response = requests.get(search_url, verify=True, timeout=15)
            if response.status_code == 200:
                json_data = response.json()
                html_data = json_data.get('list', '')
                
                more_data = json_data.get('more', 0)
                try:
                    more_data = int(more_data)  # Преобразование в число
                except ValueError:
                    more_data = 0

                # Отладочный вывод
                print(f"Проверка поля 'more': {more_data} (offset={search_url.split('offset=')[-1]})")

                soup = BeautifulSoup(html_data, 'html.parser')

                no_department_message = soup.find('p', class_='data')
                if no_department_message and 'отдел полиции не располагается' in no_department_message.get_text():
                    return [], 0

                paragraphs = soup.find_all('div', class_='data')

                # Обработка случая, когда данных нет, но more == 1
                if not paragraphs and more_data == 1:
                    print("Получен пустой ответ при наличии данных. Повторная попытка...")
                    time.sleep(3) 
                    continue  

                return [str(paragraph) for paragraph in paragraphs if paragraph], more_data
            else:
                print(f"Ошибка запроса: {response.status_code} для URL: {search_url}")
                return [], 0
        except requests.exceptions.RequestException as e:
            print(f"Ошибка запроса: {e}. Попытка {attempt + 1} из {retries}")
            time.sleep(3)
    return [], 0

def get_region_federal(id_reg):
    print(f"Начинаю сбор данных по региону {id_reg}")
    data = []
    offset = 0
    step = 10

    while True:
        search_url = (f"https://xn--b1aew.xn--p1ai/district/search?"
                      f"subject={id_reg}&subzone=&city=&street=&type=district&offset={offset}&address=")

        retry_count = 0
        max_retries = 3

        while retry_count < max_retries:
            paragraphs, more = get_districts(search_url)

            if paragraphs:
                break

            retry_count += 1
            print(f"Повторная попытка {retry_count} для offset={offset}")
            time.sleep(3)

        if not paragraphs:
            if more == 1:
                print(f"Пустой ответ при наличии данных (offset={offset}). Повторная попытка...")
                time.sleep(5)
                continue
            else:
                print(f"Данные закончились на offset = {offset}")
                break

      
        new_data = [item for item in paragraphs if item not in data]
        data.extend(new_data)
        print(f"Загружено {len(new_data)} новых записей (offset={offset})")

        if more == 0:
            print("Все данные загружены.")
            break

        offset += step 
        time.sleep(3)  

    with open(f"region_{id_reg}_data.json", mode='w', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=4)

    print(f"Данные для региона {id_reg} сохранены в файл region_{id_reg}_data.json.")
