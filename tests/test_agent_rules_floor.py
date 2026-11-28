"""The rules floor: the agent never loses what the rules found (T-1696).

The fixture catalogue lacks two products of the frozen main dev queries; their complete
records are added here, copied unchanged from the full catalogue: products.json of the
verified generation built from feed.xml SHA-256 27eaec9e…cb148 (2026-11-25), products.json
SHA-256 e586e9ed239698225a0d730032a5afd7b0d995e1406eccd6bf5ccd9514d202b8: 4Team PST Mover
(group:171065, offer 203109) and КадОфис Лайт (group:340285, offers 415877-415879,
433012-433015). The fixture feed itself is unchanged.
"""

import hashlib
import json
from pathlib import Path

import pytest

from search.agent import loop
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, LLMError, LLMResult
from search.agent.loop import agent_search
from search.agent.parse import clear_response_cache, parse_task
from search.agent.tools import vendor_matches
from search.feed import parse_feed
from search.models import Product
from search.rank import search

ROOT = Path(__file__).resolve().parents[1]
RECORDS_SHA256 = "090c2b1666b415bb6963e226fd2fe4ff85ec3e9e9d064169f6e5987b16f121b5"
FULL_FEED_RECORDS = json.loads(
    '[{"product_key":"group:171065","name":"4Team PST Mover","vendor":"4Team '
    'Corporation","vendor_url":"https://store.softline.ru/4team/","category_i'
    'ds":["870"],"category_path":["Офисные программы","Другое офисное '
    'ПО"],"product_type":"софт","variants":[{"sku":"203109","name":"4Team '
    'Corporation 4Team PST Mover (лицензия),","url":"https://store.softline.r'
    'u/4team/-203109/","price":2883,"oldprice":null,"currency":"RUR","availab'
    'le":false,"params":[{"name":"Версия","value":"другое или '
    'отсутствует","unit":null},{"name":"Совместимая '
    'архитектура/платформа","value":"другое или '
    'отсутствует","unit":null},{"name":"Срок действия","value":"Не '
    'определено","unit":null},{"name":"Способ '
    'доставки","value":"Электронный","unit":null},{"name":"Номер записи в '
    'реестре отечественного ПО","value":"другое или '
    'отсутствует","unit":null},{"name":"Компоненты пакетов","value":"другое '
    'или отсутствует","unit":null},{"name":"Тип '
    'лицензии","value":"Full","unit":null},{"name":"Лицензионная '
    'программа","value":"другое или отсутствует","unit":null},{"name":"Модель'
    ' лицензирования","value":"другое или '
    'отсутствует","unit":null},{"name":"Пользователь","value":"не '
    'определено","unit":null},{"name":"Сертификаты и '
    'стандарты","value":"другое или отсутствует","unit":null},{"name":"Тип '
    'продукта","value":"софт","unit":null},{"name":"Тип поставки","value":"эл'
    'ектронная","unit":null}],"picture":"https://img.softline.com/mcf/b40b38c'
    'dbe975b581266f27ca054e6a9/681285d3275aa6812c02/scale-dec-168x168.png","v'
    'endor_code":null,"description":"Платформа: Windows • Минимальная '
    'покупка: от 1 шт.","raw_fields":{"attributes":{"id":"203109","group_id":'
    '"171065","available":"false"},"fields":{"name":["4Team Corporation 4Team'
    ' PST Mover (лицензия),"],"vendor":["4Team Corporation"],"vendorUrl":["ht'
    'tps://store.softline.ru/4team/"],"vendorCode":[""],"url":["https://store'
    '.softline.ru/4team/-203109/"],"price":["2883"],"currencyId":["RUR"],"cat'
    'egoryId":["870"],"picture":["https://img.softline.com/mcf/b40b38cdbe975b'
    '581266f27ca054e6a9/681285d3275aa6812c02/scale-dec-168x168.png"],"deliver'
    'y":["false"],"pickup":["false"],"description":["Платформа: Windows • '
    'Минимальная покупка: от 1 шт."],"group_id":["171065"]}}}],"min_price":28'
    '83,"available":false,"picture":"https://img.softline.com/mcf/b40b38cdbe9'
    '75b581266f27ca054e6a9/681285d3275aa6812c02/scale-dec-168x168.png","descr'
    'iption":"Платформа: Windows • Минимальная покупка: от 1 '
    'шт.","raw_fields":{"vendor":"4Team '
    'Corporation","catalog_date":"2026-11-25 14:12","group_id":"171065","comp'
    'lete_server":false}},{"product_key":"group:340285","name":"КадОфис '
    'Лайт","vendor":"ООО «ЭСТИ","vendor_url":"https://store.softline.ru/esti/'
    '","category_ids":["5674"],"category_path":["Программы САПР и '
    'ГИС","Геоинформационные системы '
    '(ГИС)"],"product_type":"софт","variants":[{"sku":"415877","name":"ООО '
    '«ЭСТИ» КадОфис Лайт (модуль для Windows, модуль ГИС Аксиома), Росреестр"'
    ',"url":"https://store.softline.ru/esti/-415877/","price":32000,"oldprice'
    '":null,"currency":"RUR","available":true,"params":[{"name":"Версия","val'
    'ue":"другое или отсутствует","unit":null},{"name":"Совместимая '
    'архитектура/платформа","value":"другое или '
    'отсутствует","unit":null},{"name":"Срок действия","value":"Не '
    'определено","unit":null},{"name":"Способ '
    'доставки","value":"Электронный","unit":null},{"name":"Номер записи в '
    'реестре отечественного ПО","value":"другое или '
    'отсутствует","unit":null},{"name":"Компоненты пакетов","value":"другое '
    'или отсутствует","unit":null},{"name":"Тип '
    'лицензии","value":"Модуль","unit":null},{"name":"Лицензионная '
    'программа","value":"другое или отсутствует","unit":null},{"name":"Модель'
    ' лицензирования","value":"другое или '
    'отсутствует","unit":null},{"name":"Пользователь","value":"не '
    'определено","unit":null},{"name":"Сертификаты и '
    'стандарты","value":"другое или отсутствует","unit":null},{"name":"Тип '
    'продукта","value":"софт","unit":null},{"name":"Тип поставки","value":"эл'
    'ектронная","unit":null}],"picture":"https://img.softline.com/mcf/2d31576'
    'b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec-168x168.png","v'
    'endor_code":null,"description":"Платформа: Windows • Тип лицензии: '
    'модуль • Минимальная покупка: от 1 шт.","raw_fields":{"attributes":{"id"'
    ':"415877","group_id":"340285","available":"true"},"fields":{"name":["ООО'
    ' «ЭСТИ» КадОфис Лайт (модуль для Windows, модуль ГИС Аксиома), '
    'Росреестр"],"vendor":["ООО «ЭСТИ»"],"vendorUrl":["https://store.softline'
    '.ru/esti/"],"vendorCode":[""],"url":["https://store.softline.ru/esti/-41'
    '5877/"],"price":["32000"],"currencyId":["RUR"],"categoryId":["5674"],"pi'
    'cture":["https://img.softline.com/mcf/2d31576b463bd8b461c220cc5243dc5c/6'
    '5e716391e70b65e7902/scale-dec-168x168.png"],"delivery":["false"],"pickup'
    '":["false"],"description":["Платформа: Windows • Тип лицензии: модуль • '
    'Минимальная покупка: от 1 '
    'шт."],"group_id":["340285"]}}},{"sku":"415878","name":"ООО «ЭСТИ» '
    'КадОфис Лайт (модуль для Windows, модуль ГИС Аксиома), Лесная декларация'
    ' и отчеты","url":"https://store.softline.ru/esti/-415878/","price":47000'
    ',"oldprice":null,"currency":"RUR","available":true,"params":[{"name":"Сп'
    'особ доставки","value":"Электронный","unit":null},{"name":"Компоненты '
    'пакетов","value":"другое или отсутствует","unit":null},{"name":"Срок '
    'действия","value":"Не определено","unit":null},{"name":"Лицензионная '
    'программа","value":"другое или отсутствует","unit":null},{"name":"Модель'
    ' лицензирования","value":"другое или '
    'отсутствует","unit":null},{"name":"Пользователь","value":"не '
    'определено","unit":null},{"name":"Тип '
    'лицензии","value":"Модуль","unit":null},{"name":"Номер записи в реестре '
    'отечественного ПО","value":"другое или '
    'отсутствует","unit":null},{"name":"Сертификаты и '
    'стандарты","value":"другое или '
    'отсутствует","unit":null},{"name":"Совместимая '
    'архитектура/платформа","value":"другое или '
    'отсутствует","unit":null},{"name":"Версия","value":"другое или '
    'отсутствует","unit":null},{"name":"Тип '
    'продукта","value":"софт","unit":null},{"name":"Тип поставки","value":"эл'
    'ектронная","unit":null}],"picture":"https://img.softline.com/mcf/2d31576'
    'b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec-168x168.png","v'
    'endor_code":null,"description":"Платформа: Windows • Тип лицензии: '
    'модуль • Минимальная покупка: от 1 шт.","raw_fields":{"attributes":{"id"'
    ':"415878","group_id":"340285","available":"true"},"fields":{"name":["ООО'
    ' «ЭСТИ» КадОфис Лайт (модуль для Windows, модуль ГИС Аксиома), Лесная '
    'декларация и отчеты"],"vendor":["ООО «ЭСТИ»"],"vendorUrl":["https://stor'
    'e.softline.ru/esti/"],"vendorCode":[""],"url":["https://store.softline.r'
    'u/esti/-415878/"],"price":["47000"],"currencyId":["RUR"],"categoryId":["'
    '5674"],"picture":["https://img.softline.com/mcf/2d31576b463bd8b461c220cc'
    '5243dc5c/65e716391e70b65e7902/scale-dec-168x168.png"],"delivery":["false'
    '"],"pickup":["false"],"description":["Платформа: Windows • Тип лицензии:'
    ' модуль • Минимальная покупка: от 1 '
    'шт."],"group_id":["340285"]}}},{"sku":"415879","name":"ООО «ЭСТИ» '
    'КадОфис Лайт (модуль для Windows, модуль ГИС Аксиома), Проект освоения '
    'лесов, проект лесовосстановления","url":"https://store.softline.ru/esti/'
    '-415879/","price":47000,"oldprice":null,"currency":"RUR","available":tru'
    'e,"params":[{"name":"Способ '
    'доставки","value":"Электронный","unit":null},{"name":"Компоненты '
    'пакетов","value":"другое или отсутствует","unit":null},{"name":"Срок '
    'действия","value":"Не определено","unit":null},{"name":"Лицензионная '
    'программа","value":"другое или отсутствует","unit":null},{"name":"Модель'
    ' лицензирования","value":"другое или '
    'отсутствует","unit":null},{"name":"Пользователь","value":"не '
    'определено","unit":null},{"name":"Тип '
    'лицензии","value":"Модуль","unit":null},{"name":"Номер записи в реестре '
    'отечественного ПО","value":"другое или '
    'отсутствует","unit":null},{"name":"Сертификаты и '
    'стандарты","value":"другое или '
    'отсутствует","unit":null},{"name":"Совместимая '
    'архитектура/платформа","value":"другое или '
    'отсутствует","unit":null},{"name":"Версия","value":"другое или '
    'отсутствует","unit":null},{"name":"Тип '
    'продукта","value":"софт","unit":null},{"name":"Тип поставки","value":"эл'
    'ектронная","unit":null}],"picture":"https://img.softline.com/mcf/2d31576'
    'b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec-168x168.png","v'
    'endor_code":null,"description":"Платформа: Windows • Тип лицензии: '
    'модуль • Минимальная покупка: от 1 шт.","raw_fields":{"attributes":{"id"'
    ':"415879","group_id":"340285","available":"true"},"fields":{"name":["ООО'
    ' «ЭСТИ» КадОфис Лайт (модуль для Windows, модуль ГИС Аксиома), Проект '
    'освоения лесов, проект лесовосстановления"],"vendor":["ООО «ЭСТИ»"],"ven'
    'dorUrl":["https://store.softline.ru/esti/"],"vendorCode":[""],"url":["ht'
    'tps://store.softline.ru/esti/-415879/"],"price":["47000"],"currencyId":['
    '"RUR"],"categoryId":["5674"],"picture":["https://img.softline.com/mcf/2d'
    '31576b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec-168x168.pn'
    'g"],"delivery":["false"],"pickup":["false"],"description":["Платформа: '
    'Windows • Тип лицензии: модуль • Минимальная покупка: от 1 '
    'шт."],"group_id":["340285"]}}},{"sku":"433012","name":"ООО «ЭСТИ» '
    'КадОфис Лайт, Модуль для Windows, модуль ГИС Аксиома (обновление в '
    'течение года), Росреестр","url":"https://store.softline.ru/esti/-433012/'
    '","price":17000,"oldprice":null,"currency":"RUR","available":true,"param'
    's":[{"name":"Способ '
    'доставки","value":"Электронный","unit":null},{"name":"Компоненты '
    'пакетов","value":"другое или отсутствует","unit":null},{"name":"Срок '
    'действия","value":"Не определено","unit":null},{"name":"Лицензионная '
    'программа","value":"другое или отсутствует","unit":null},{"name":"Модель'
    ' лицензирования","value":"другое или '
    'отсутствует","unit":null},{"name":"Пользователь","value":"не '
    'определено","unit":null},{"name":"Тип '
    'лицензии","value":"Обновление","unit":null},{"name":"Тип '
    'лицензии","value":"Модуль","unit":null},{"name":"Номер записи в реестре '
    'отечественного ПО","value":"другое или '
    'отсутствует","unit":null},{"name":"Сертификаты и '
    'стандарты","value":"другое или '
    'отсутствует","unit":null},{"name":"Совместимая '
    'архитектура/платформа","value":"другое или '
    'отсутствует","unit":null},{"name":"Версия","value":"другое или '
    'отсутствует","unit":null},{"name":"Тип '
    'продукта","value":"софт","unit":null},{"name":"Тип поставки","value":"эл'
    'ектронная","unit":null}],"picture":"https://img.softline.com/mcf/2d31576'
    'b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec-168x168.png","v'
    'endor_code":null,"description":"Платформа: Windows • Тип лицензии: '
    'модуль, обновление • Минимальная покупка: от 1 шт.","raw_fields":{"attri'
    'butes":{"id":"433012","group_id":"340285","available":"true"},"fields":{'
    '"name":["ООО «ЭСТИ» КадОфис Лайт, Модуль для Windows, модуль ГИС Аксиома'
    ' (обновление в течение года), Росреестр"],"vendor":["ООО «ЭСТИ»"],"vendo'
    'rUrl":["https://store.softline.ru/esti/"],"vendorCode":[""],"url":["http'
    's://store.softline.ru/esti/-433012/"],"price":["17000"],"currencyId":["R'
    'UR"],"categoryId":["5674"],"picture":["https://img.softline.com/mcf/2d31'
    '576b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec-168x168.png"'
    '],"delivery":["false"],"pickup":["false"],"description":["Платформа: '
    'Windows • Тип лицензии: модуль, обновление • Минимальная покупка: от 1 '
    'шт."],"group_id":["340285"]}}},{"sku":"433013","name":"ООО «ЭСТИ» '
    'КадОфис Лайт, Модуль для Windows, модуль ГИС Аксиома (обновление в '
    'течение года), Лесная декларация и отчеты","url":"https://store.softline'
    '.ru/esti/-433013/","price":22000,"oldprice":null,"currency":"RUR","avail'
    'able":true,"params":[{"name":"Способ '
    'доставки","value":"Электронный","unit":null},{"name":"Компоненты '
    'пакетов","value":"другое или отсутствует","unit":null},{"name":"Срок '
    'действия","value":"Не определено","unit":null},{"name":"Лицензионная '
    'программа","value":"другое или отсутствует","unit":null},{"name":"Модель'
    ' лицензирования","value":"другое или '
    'отсутствует","unit":null},{"name":"Пользователь","value":"не '
    'определено","unit":null},{"name":"Тип '
    'лицензии","value":"Обновление","unit":null},{"name":"Тип '
    'лицензии","value":"Модуль","unit":null},{"name":"Номер записи в реестре '
    'отечественного ПО","value":"другое или '
    'отсутствует","unit":null},{"name":"Сертификаты и '
    'стандарты","value":"другое или '
    'отсутствует","unit":null},{"name":"Совместимая '
    'архитектура/платформа","value":"другое или '
    'отсутствует","unit":null},{"name":"Версия","value":"другое или '
    'отсутствует","unit":null},{"name":"Тип '
    'продукта","value":"софт","unit":null},{"name":"Тип поставки","value":"эл'
    'ектронная","unit":null}],"picture":"https://img.softline.com/mcf/2d31576'
    'b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec-168x168.png","v'
    'endor_code":null,"description":"Платформа: Windows • Тип лицензии: '
    'модуль, обновление • Минимальная покупка: от 1 шт.","raw_fields":{"attri'
    'butes":{"id":"433013","group_id":"340285","available":"true"},"fields":{'
    '"name":["ООО «ЭСТИ» КадОфис Лайт, Модуль для Windows, модуль ГИС Аксиома'
    ' (обновление в течение года), Лесная декларация и '
    'отчеты"],"vendor":["ООО «ЭСТИ»"],"vendorUrl":["https://store.softline.ru'
    '/esti/"],"vendorCode":[""],"url":["https://store.softline.ru/esti/-43301'
    '3/"],"price":["22000"],"currencyId":["RUR"],"categoryId":["5674"],"pictu'
    're":["https://img.softline.com/mcf/2d31576b463bd8b461c220cc5243dc5c/65e7'
    '16391e70b65e7902/scale-dec-168x168.png"],"delivery":["false"],"pickup":['
    '"false"],"description":["Платформа: Windows • Тип лицензии: модуль, '
    'обновление • Минимальная покупка: от 1 '
    'шт."],"group_id":["340285"]}}},{"sku":"433014","name":"ООО «ЭСТИ» '
    'КадОфис Лайт, Модуль для Windows, модуль ГИС Аксиома (обновление в '
    'течение года), Проект освоения лесов,","url":"https://store.softline.ru/'
    'esti/-433014/","price":22000,"oldprice":null,"currency":"RUR","available'
    '":true,"params":[{"name":"Способ '
    'доставки","value":"Электронный","unit":null},{"name":"Компоненты '
    'пакетов","value":"другое или отсутствует","unit":null},{"name":"Срок '
    'действия","value":"Не определено","unit":null},{"name":"Лицензионная '
    'программа","value":"другое или отсутствует","unit":null},{"name":"Модель'
    ' лицензирования","value":"другое или '
    'отсутствует","unit":null},{"name":"Пользователь","value":"не '
    'определено","unit":null},{"name":"Тип '
    'лицензии","value":"Обновление","unit":null},{"name":"Тип '
    'лицензии","value":"Модуль","unit":null},{"name":"Номер записи в реестре '
    'отечественного ПО","value":"другое или '
    'отсутствует","unit":null},{"name":"Сертификаты и '
    'стандарты","value":"другое или '
    'отсутствует","unit":null},{"name":"Совместимая '
    'архитектура/платформа","value":"другое или '
    'отсутствует","unit":null},{"name":"Версия","value":"другое или '
    'отсутствует","unit":null},{"name":"Тип '
    'продукта","value":"софт","unit":null},{"name":"Тип поставки","value":"эл'
    'ектронная","unit":null}],"picture":"https://img.softline.com/mcf/2d31576'
    'b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec-168x168.png","v'
    'endor_code":null,"description":"Платформа: Windows • Тип лицензии: '
    'модуль, обновление • Минимальная покупка: от 1 шт.","raw_fields":{"attri'
    'butes":{"id":"433014","group_id":"340285","available":"true"},"fields":{'
    '"name":["ООО «ЭСТИ» КадОфис Лайт, Модуль для Windows, модуль ГИС Аксиома'
    ' (обновление в течение года), Проект освоения лесов,"],"vendor":["ООО «Э'
    'СТИ»"],"vendorUrl":["https://store.softline.ru/esti/"],"vendorCode":[""]'
    ',"url":["https://store.softline.ru/esti/-433014/"],"price":["22000"],"cu'
    'rrencyId":["RUR"],"categoryId":["5674"],"picture":["https://img.softline'
    '.com/mcf/2d31576b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec'
    '-168x168.png"],"delivery":["false"],"pickup":["false"],"description":["П'
    'латформа: Windows • Тип лицензии: модуль, обновление • Минимальная '
    'покупка: от 1 шт."],"group_id":["340285"]}}},{"sku":"433015","name":"ООО'
    ' «ЭСТИ» КадОфис Лайт, Модуль для Windows, модуль ГИС Аксиома (обновление'
    ' в течение года), Материально-денежная","url":"https://store.softline.ru'
    '/esti/-433015/","price":33000,"oldprice":null,"currency":"RUR","availabl'
    'e":true,"params":[{"name":"Способ '
    'доставки","value":"Электронный","unit":null},{"name":"Компоненты '
    'пакетов","value":"другое или отсутствует","unit":null},{"name":"Срок '
    'действия","value":"Не определено","unit":null},{"name":"Лицензионная '
    'программа","value":"другое или отсутствует","unit":null},{"name":"Модель'
    ' лицензирования","value":"другое или '
    'отсутствует","unit":null},{"name":"Пользователь","value":"не '
    'определено","unit":null},{"name":"Тип '
    'лицензии","value":"Обновление","unit":null},{"name":"Тип '
    'лицензии","value":"Модуль","unit":null},{"name":"Номер записи в реестре '
    'отечественного ПО","value":"другое или '
    'отсутствует","unit":null},{"name":"Сертификаты и '
    'стандарты","value":"другое или '
    'отсутствует","unit":null},{"name":"Совместимая '
    'архитектура/платформа","value":"другое или '
    'отсутствует","unit":null},{"name":"Версия","value":"другое или '
    'отсутствует","unit":null},{"name":"Тип '
    'продукта","value":"софт","unit":null},{"name":"Тип поставки","value":"эл'
    'ектронная","unit":null}],"picture":"https://img.softline.com/mcf/2d31576'
    'b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec-168x168.png","v'
    'endor_code":null,"description":"Платформа: Windows • Тип лицензии: '
    'модуль, обновление • Минимальная покупка: от 1 шт.","raw_fields":{"attri'
    'butes":{"id":"433015","group_id":"340285","available":"true"},"fields":{'
    '"name":["ООО «ЭСТИ» КадОфис Лайт, Модуль для Windows, модуль ГИС Аксиома'
    ' (обновление в течение года), Материально-денежная"],"vendor":["ООО «ЭСТ'
    'И»"],"vendorUrl":["https://store.softline.ru/esti/"],"vendorCode":[""],"'
    'url":["https://store.softline.ru/esti/-433015/"],"price":["33000"],"curr'
    'encyId":["RUR"],"categoryId":["5674"],"picture":["https://img.softline.c'
    'om/mcf/2d31576b463bd8b461c220cc5243dc5c/65e716391e70b65e7902/scale-dec-1'
    '68x168.png"],"delivery":["false"],"pickup":["false"],"description":["Пла'
    'тформа: Windows • Тип лицензии: модуль, обновление • Минимальная '
    'покупка: от 1 шт."],"group_id":["340285"]}}}],"min_price":17000,"availab'
    'le":true,"picture":"https://img.softline.com/mcf/2d31576b463bd8b461c220c'
    'c5243dc5c/65e716391e70b65e7902/scale-dec-168x168.png","description":"Пла'
    'тформа: Windows • Тип лицензии: модуль • Минимальная покупка: от 1 '
    'шт.","raw_fields":{"vendor":"ООО «ЭСТИ»","catalog_date":"2026-11-25 '
    '14:12","group_id":"340285","complete_server":false}}]'
)


NONSENSE = {
    "intent": "nonsense",
    "kind": None,
    "category": None,
    "vendors_include": [],
    "vendors_exclude": [],
    "family": None,
    "edition": None,
    "version": None,
    "constraints": dict.fromkeys(
        ("users", "devices", "duration_months", "os", "license_type", "budget_rub")
    ),
    "segment": None,
    "search_queries": ["nonsense"],
}


class NonsenseProvider:
    """Reads every query as nonsense; a judge request fails."""

    name = "fake"
    model = "fake-nonsense"

    def __init__(self, *, cached_tokens=0):
        self.calls = []
        self.cached_tokens = cached_tokens

    def complete_json(self, *, system, user, schema, timeout_s):
        self.calls.append(user)
        if schema != TASK_RECORD_JSON_SCHEMA:
            raise LLMError("the fake answers the parse schema only")
        return LLMResult(
            dict(NONSENSE), self.model, 1000, 100, 1.0, False, cached_tokens=self.cached_tokens
        )


@pytest.fixture(scope="module")
def products():
    added = [Product.from_dict(record) for record in FULL_FEED_RECORDS]
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml") + added


@pytest.fixture(scope="module")
def catalog(products):
    return {p.product_key: p for p in products}


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    clear_response_cache()
    for name in ("IN", "OUT", "CACHED"):
        monkeypatch.delenv(f"SEARCH_LLM_PRICE_{name}_RUB_PER_1K", raising=False)
    # A loaded runner must not turn the floor's evidence into a budget cut.
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)
    yield
    clear_response_cache()


def rules_first(query, products):
    """The rules' own card 1: the rules pipeline, or the vendor only their parse corrected."""
    record, _ = parse_task(query, products)
    response, answered, _ = loop._rules_answer(
        query, products, record, index_dir=None, knowledge_dir="knowledge"
    )
    relevant = [card for card in response["results"] if card["relevant"] is True]
    return (relevant[0]["product_key"] if relevant else None), answered


def test_added_records_are_the_full_catalogue_copies(products):
    text = json.dumps(FULL_FEED_RECORDS, ensure_ascii=False, sort_keys=True)
    assert hashlib.sha256(text.encode()).hexdigest() == RECORDS_SHA256
    names = {p.product_key: p.name for p in products}
    assert names["group:171065"] == "4Team PST Mover"
    assert names["group:340285"] == "КадОфис Лайт"
    assert len(names) == len(products)


@pytest.mark.parametrize(
    "query, mechanism",
    [
        ("vjqjabc cnfylfhnysq 3", "layout"),
        ("4еуфь зые ьщмук", "layout"),
        ("kadofis layt", "translit"),
        ("fynbdbhec", "layout"),
        ("kasperski", None),
    ],
)
def test_a2_nonsense_llm_still_gets_the_rules_first_card(products, query, mechanism):
    # The rules recognise the query themselves, before any floor or LLM.
    found = search(query, products)
    entities = found["understanding"]["entities"]
    expected, answered = rules_first(query, products)
    assert expected is not None
    if mechanism is None:
        # Only the rules' parse repairs this brand; the pipeline answers its vendor.
        assert entities == [] and answered == "Лаборатория Касперского"
    else:
        assert entities and entities[0]["mechanism"] == mechanism and answered is None
    provider = NonsenseProvider()
    result = agent_search(query, products, provider=provider)
    exact = [card for card in result.cards if card.role == "exact"]
    assert exact and exact[0].product_key == expected
    assert result.cards[0].product_key == expected
    assert any(note.startswith("Маршрут: простой запрос") for note in result.trace.notes)


@pytest.mark.parametrize("query", ["qwertyzxcv", "рецепт торта"])
def test_a2_nonsense_stays_empty(products, query):
    provider = NonsenseProvider()
    result = agent_search(query, products, provider=provider)
    assert not [card for card in result.cards if card.role == "exact"]
    assert result.cards == []
    assert len(provider.calls) == 1 and result.trace.understood.intent == "nonsense"
    assert not any(note.startswith("Страховка правилами") for note in result.trace.notes)
    assert not any(call.tool == "rules_search" for call in result.trace.tool_calls)
    assert any("карточки не подставлены" in note for note in result.trace.notes)


@pytest.mark.parametrize(
    "query",
    [
        "4Team PST Mover для офиса",
        "vjqjabc cnfylfhnysq 3 для офиса",
        "антивирус до 50000 руб",
        "fynbdbhec для офиса",
    ],
)
def test_complex_query_read_as_nonsense_shows_the_rules_cards(products, query):
    # The agent path runs: the LLM is asked, reads nonsense, and the rules' cards stand.
    expected, _ = rules_first(query, products)
    assert expected is not None
    provider = NonsenseProvider()
    result = agent_search(query, products, provider=provider)
    assert len(provider.calls) == 1 and result.trace.fast_path is False
    assert any(note.startswith("Маршрут: сложный запрос") for note in result.trace.notes)
    assert result.trace.understood.intent == "nonsense"
    assert result.cards and result.cards[0].product_key == expected
    assert all(card.role == "exact" for card in result.cards)
    assert all(card.reasons[0].startswith("Найден правилами: ") for card in result.cards)
    floor = [n for n in result.trace.notes if n.startswith("Страховка правилами")]
    assert len(floor) == 1 and "запрос сочтён бессмысленным" in floor[0]
    assert [call.tool for call in result.trace.tool_calls] == ["rules_search"]
    assert result.trace.tool_calls[0].result_count == len(result.cards)
    assert not any("карточки не подставлены" in note for note in result.trace.notes)
    json.dumps(result.to_dict(), ensure_ascii=False, allow_nan=False)


def assert_no_kaspersky(result, catalog):
    for card in result.cards:
        assert not vendor_matches(catalog[card.product_key].vendor, "Kaspersky")
        assert "kaspersky" not in card.title.casefold()
    for item in result.bundle:
        assert not vendor_matches(catalog[item["product_key"]].vendor, "Kaspersky")


@pytest.mark.parametrize(
    "query",
    [
        "антивирус кроме Kaspersky",
        "антивирус не Kaspersky",
        "антивирусы, кроме Kaspersky",
        "антивирус без касперского",
    ],
)
def test_the_floor_never_brings_back_an_excluded_vendor(products, catalog, query):
    unfiltered = search("антивирус", products)["results"]
    assert any(vendor_matches(c["vendor"], "Kaspersky") for c in unfiltered if c["relevant"])
    # The LLM that read nonsense resolved no exclusion; the rules' reading still binds.
    record, _ = parse_task(query, products)
    assert record.vendors_exclude
    for provider in (NonsenseProvider(), None):
        result = agent_search(query, products, provider=provider)
        assert result.cards
        assert_no_kaspersky(result, catalog)
    floored = agent_search(query, products, provider=NonsenseProvider())
    assert any(n.startswith("Страховка правилами") for n in floored.trace.notes)


def test_an_exclusion_no_reading_resolved_keeps_the_floor_away(products, catalog):
    # Neither the rules nor the LLM resolve 'кроме касперыча': whatever it excludes, the
    # rules' cards are not shown in its place.
    query = "антивирус кроме касперыча"
    record, _ = parse_task(query, products)
    assert record.vendors_exclude == []
    assert not search(query, products)["understanding"]["constraints"].get("excluded_entities")
    result = agent_search(query, products, provider=NonsenseProvider())
    assert result.cards == []
    assert not any(n.startswith("Страховка правилами") for n in result.trace.notes)
    assert any("исключение" in n for n in result.trace.notes if n.startswith("Маршрут"))


@pytest.mark.parametrize("query", ["антивирус кроме Dr.Web и касперыча"])
def test_a_partly_unresolved_exclusion_keeps_the_floor_away(products, catalog, query):
    # Dr.Web is resolved, 'касперыча' is not: the rules' cards may show what it excludes.
    record, _ = parse_task(query, products)
    assert record.vendors_exclude == ["Доктор Веб"]
    result = agent_search(query, products, provider=NonsenseProvider(), deterministic=True)
    assert_no_kaspersky(result, catalog)
    assert not any(vendor_matches(catalog[c.product_key].vendor, "Dr.Web") for c in result.cards)
    assert not any(n.startswith("Страховка правилами") for n in result.trace.notes)


@pytest.mark.parametrize("budget", [1, 1000, 50000])
def test_the_floor_never_shows_a_card_over_the_budget(products, budget):
    query = f"антивирус до {budget} руб"
    result = agent_search(query, products, provider=NonsenseProvider(), deterministic=True)
    assert result.trace.understood.constraints.budget_rub == budget
    for card in result.cards:
        assert card.price is not None and float(card.price) <= budget
    if budget == 1:
        assert result.cards == []
        assert not any(n.startswith("Страховка правилами") for n in result.trace.notes)
    else:
        assert result.cards


def test_the_floor_never_calls_an_unconfirmed_platform_an_exact_match(products):
    # The task names macOS; no SKU's platform is confirmed, so no card is restored as exact.
    query = "антивирус для macOS"
    result = agent_search(query, products, provider=NonsenseProvider(), deterministic=True)
    assert result.trace.understood.constraints.os == "macOS"
    for card in result.cards:
        assert card.role != "exact" or card.checks.get("os") == "match"
    assert not any(n.startswith("Страховка правилами") for n in result.trace.notes)


def test_role_correction_keeps_platform_caveats_and_rejections(products):
    # Without an LLM the agent verifies the platform; the floor never calls a card whose
    # platform is unconfirmed an exact match, nor shows one the verifier rejected.
    result = agent_search("антивирус для Astra Linux", products)
    rejected = {r.product_key for r in result.trace.rejected}
    assert result.cards
    for card in result.cards:
        assert card.product_key not in rejected
        if card.role == "exact":
            assert card.checks.get("os") == "match"
    wrong_platform = {r.product_key for r in result.trace.rejected if r.reason_code in {
        "wrong_platform", "excluded_vendor", "constraint_conflict"
    }}
    assert not wrong_platform & {card.product_key for card in result.cards}


def test_role_correction_keeps_a_rejected_named_product_out(products, catalog):
    # The named product fails its version: the analogs stay analogs and it stays rejected.
    query = "Microsoft Office Standard 2019 версии 2016"
    wanted = next(p.product_key for p in products if p.name == "Microsoft Office Standard 2019")
    result = agent_search(query, products)
    assert any(r.product_key == wanted and r.reason_code == "wrong_version"
               for r in result.trace.rejected)
    assert wanted not in {card.product_key for card in result.cards}
    assert result.cards and all(card.role == "analog" for card in result.cards)


def test_a_simple_vendor_query_shows_rules_matches_as_matches(products, catalog):
    # 'каспер' names the vendor: its products are matches, not stand-ins for the word.
    expected, _ = rules_first("каспер", products)
    result = agent_search("каспер", products)
    assert result.trace.fast_path is True
    assert result.cards[0].product_key == expected and result.cards[0].role == "exact"
    assert sum(card.role == "exact" for card in result.cards) <= 2
    for card in result.cards:
        if card.role == "exact":
            assert vendor_matches(catalog[card.product_key].vendor, "Kaspersky")
            assert not any(r.startswith("Отличие от запрошенного") for r in card.reasons)
            assert not any(r.startswith("Альтернатива:") for r in card.reasons)


def test_cached_tokens_are_counted_and_priced_at_the_cached_rate(products, monkeypatch):
    monkeypatch.setenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "0.2")
    monkeypatch.setenv("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", "0.3")
    monkeypatch.setenv("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K", "0.05")
    query = "4Team PST Mover для офиса"
    result = agent_search(query, products, provider=NonsenseProvider(cached_tokens=800))
    trace = result.trace
    assert (trace.llm_calls, trace.prompt_tokens, trace.completion_tokens) == (1, 1000, 100)
    assert trace.cached_tokens == 800
    # 200 uncached input tokens at 0.2, 800 cached at 0.05, 100 output at 0.3 per 1000.
    assert trace.cost_rub == pytest.approx((200 * 0.2 + 800 * 0.05 + 100 * 0.3) / 1000)
    assert result.to_dict()["trace"]["cached_tokens"] == 800
    # Without a cached price, cached input costs the input price.
    clear_response_cache()
    monkeypatch.delenv("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K")
    provider = NonsenseProvider(cached_tokens=800)
    plain = agent_search(query, products, provider=provider)
    assert plain.trace.cost_rub == pytest.approx((1000 * 0.2 + 100 * 0.3) / 1000)
    # A repeated request is a cache hit: its usage is kept and it costs nothing more.
    again = agent_search(query, products, provider=provider)
    assert len(provider.calls) == 1
    assert again.trace.cache_hits == 1 and again.trace.cost_rub == 0.0


def test_no_provider_and_simple_routes_make_no_llm_call(products):
    for query in ("vjqjabc cnfylfhnysq 3", "kasperski", "fynbdbhec"):
        provider = NonsenseProvider()
        result = agent_search(query, products, provider=provider)
        assert provider.calls == [] and result.trace.llm_calls == 0
        assert result.trace.understood.source == "rules" and result.trace.fast_path is True
        assert "LLM не подключена: запрос разобран правилами" not in result.trace.notes
